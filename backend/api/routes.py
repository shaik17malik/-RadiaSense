import json, uuid, platform, time, os
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Header, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr, Field
from .. import config, db as D, security
from ..services import preprocessing as pp, model_manager as mm, report_generator as rg, pdf_export

router = APIRouter()
START = time.time()


# ---------- auth ----------
def current_user(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Not authenticated")
    try:
        uid = int(security.decode_token(authorization[7:])["sub"])
    except Exception:
        raise HTTPException(401, "Invalid or expired session")
    with D.get_db() as db:
        u = db.execute("SELECT id,email,name,role,active,preferences FROM users WHERE id=?", (uid,)).fetchone()
    if not u or not u["active"]:
        raise HTTPException(401, "Account not found or disabled")
    return dict(u)


def admin_only(u=Depends(current_user)):
    if u["role"] != "admin":
        raise HTTPException(403, "Administrator access required")
    return u


class LoginIn(BaseModel):
    email: str
    password: str


class ReviewIn(BaseModel):
    status: str = Field(pattern="^(approved|rejected|needs_changes)$")
    comment: Optional[str] = Field(None, max_length=2000)


class PasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)

class CreateUserIn(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    name: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(pattern=r"^(radiologist|admin)$")


class ReportIn(BaseModel):
    scan_id: str


def _public(u): return {k: u[k] for k in ("id", "email", "name", "role")}


@router.post("/api/auth/login")
def login(b: LoginIn):
    with D.get_db() as db:
        u = db.execute("SELECT * FROM users WHERE email=?", (b.email.lower(),)).fetchone()
        ok = bool(u and u["active"] and security.verify_password(b.password, u["password_hash"]))
        D.audit(db, u["id"] if u else None, "login_ok" if ok else "login_failed", b.email)
    if not ok:
        raise HTTPException(401, "Incorrect email or password")
    return {"access_token": security.create_token(u["id"], u["role"]), "token_type": "bearer", "user": _public(u)}


@router.get("/api/auth/me")
def me(u=Depends(current_user)):
    return {**_public(u), "preferences": json.loads(u["preferences"] or "{}")}


@router.patch("/api/auth/me/preferences")
def set_prefs(prefs: dict, u=Depends(current_user)):
    allowed = {k: prefs[k] for k in ("theme", "default_model_chest", "default_model_brain") if k in prefs}
    with D.get_db() as db:
        db.execute("UPDATE users SET preferences=? WHERE id=?", (json.dumps(allowed), u["id"]))
    return allowed


@router.post("/api/auth/change-password")
def change_pw(b: PasswordIn, u=Depends(current_user)):
    with D.get_db() as db:
        row = db.execute("SELECT password_hash FROM users WHERE id=?", (u["id"],)).fetchone()
        if not security.verify_password(b.current_password, row["password_hash"]):
            raise HTTPException(400, "Current password is incorrect")
        db.execute("UPDATE users SET password_hash=? WHERE id=?", (security.hash_password(b.new_password), u["id"]))
        D.audit(db, u["id"], "password_changed")
    return {"ok": True}


@router.get("/api/users")
def users(_=Depends(admin_only)):
    with D.get_db() as db:
        return [dict(r) for r in db.execute("SELECT id,email,name,role,active,created_at FROM users ORDER BY id")]

@router.post("/api/users", status_code=201)
def create_user(b: CreateUserIn, admin=Depends(admin_only)):
    with D.get_db() as db:
        if db.execute("SELECT 1 FROM users WHERE email=?", (b.email.lower(),)).fetchone():
            raise HTTPException(409, "Email already registered")
        cur = db.execute("INSERT INTO users(email,name,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                         (b.email.lower(), b.name, security.hash_password(b.password), b.role, D.now()))
        D.audit(db, admin["id"], "user_created", f"{b.email.lower()} role={b.role}")
    return {"id": cur.lastrowid, "email": b.email.lower(), "name": b.name, "role": b.role}


@router.patch("/api/users/{uid}/active")
def toggle_user(uid: int, active: bool, a=Depends(admin_only)):
    if uid == a["id"]:
        raise HTTPException(400, "You cannot disable your own account")
    with D.get_db() as db:
        db.execute("UPDATE users SET active=? WHERE id=?", (int(active), uid)); D.audit(db, a["id"], "user_active", f"{uid}={active}")
    return {"ok": True}


# ---------- system / models ----------
@router.get("/api/system/status")
def system_status(u=Depends(current_user)):
    models = mm.list_models()
    gpu = False
    if mm.torch_available():
        import torch; gpu = torch.cuda.is_available()
    with D.get_db() as db:
        errs = [dict(r) for r in db.execute("SELECT * FROM errors ORDER BY id DESC LIMIT 10")]
        lat = db.execute("SELECT AVG(latency_ms) a, MAX(latency_ms) m FROM scans").fetchone()
    return {"api": "ok", "version": config.APP_VERSION, "uptime_s": int(time.time() - START), "python": platform.python_version(),
            "torch_installed": mm.torch_available(), "gpu_available": gpu, "models_available": sum(m["weights_present"] for m in models),
            "models_total": len(models), "avg_latency_ms": round(lat["a"], 1) if lat["a"] else None,
            "max_latency_ms": lat["m"], "recent_errors": errs, "external_ai_enabled": False}


@router.get("/api/models")
def models(_=Depends(current_user)):
    return {"models": mm.list_models(), "planned": mm.FUTURE}


@router.get("/api/models/metrics")
def model_metrics(_=Depends(current_user)):
    return [{"id": m["id"], "name": m["name"], "status": m["status"], "metrics": m["metrics"]} for m in mm.list_models()]

@router.get("/api/models/{model_id}/readiness")
def model_readiness(model_id: str, _=Depends(current_user)):
    if mm.get_entry(model_id) is None:
        raise HTTPException(404, "Unknown model")
    return {"model_id": model_id, **mm.model_readiness(model_id)}


# ---------- scans ----------
def _scan_row(r, full=False):
    d = {"id": r["id"], "patient_ref": r["patient_ref"], "modality": r["modality"], "model_id": r["model_id"], "created_at": r["created_at"],
         "latency_ms": r["latency_ms"], "filename": r["filename"], "review_status": r["review_status"] if "review_status" in r.keys() else None,
         "report_id": r["report_id"] if "report_id" in r.keys() else None}
    res = json.loads(r["result_json"])
    d["findings"] = res.get("positives") or ([res["top"]["label"]] if res["task"] == "multiclass" else [])
    d["top"] = res["top"]
    if full:
        d["result"] = res; d["quality"] = json.loads(r["quality_json"] or "{}"); d["user_id"] = r["user_id"]
    return d


SCAN_SQL = ("SELECT s.*, r.id report_id, r.review_status FROM scans s LEFT JOIN reports r ON r.scan_id=s.id ")


def _get_scan(db, scan_id, u):
    r = db.execute(SCAN_SQL + "WHERE s.id=?", (scan_id,)).fetchone()
    if not r or (u["role"] != "admin" and r["user_id"] != u["id"]):
        raise HTTPException(404, "Scan not found")
    return r


@router.post("/api/scans/analyze")
async def analyze(file: UploadFile = File(...), modality: str = Form(...), model_id: str = Form(...), patient_ref: str = Form(""),
                  u=Depends(current_user)):
    from ..services import inference
    if modality not in ("chest_xray", "brain_mri"):
        raise HTTPException(422, "modality must be chest_xray or brain_mri")
    entry = mm.get_entry(model_id)
    if not entry or entry["modality"] != modality:
        raise HTTPException(422, "Selected model is not compatible with this modality")
    if len(patient_ref) > 40:
        raise HTTPException(422, "Patient reference is too long (max 40 characters). Use a pseudonymous ID, never a name.")
    data = await file.read(config.MAX_UPLOAD_MB * 1024 * 1024 + 1)
    try:
        img, quality = pp.validate_upload(file.filename or "", data)
    except pp.InvalidImage as e:
        raise HTTPException(422, str(e))
    if not quality["usable"]:
        raise HTTPException(422, "Image rejected: " + " ".join(quality["warnings"]))
    if not mm.torch_available():
        raise HTTPException(503, "PyTorch is not installed. Run setup.bat (or pip install -r requirements.txt).")
    scan_id = "SCN-" + uuid.uuid4().hex[:10].upper()
    try:
        result = inference.run_analysis(img, model_id, scan_id)
    except FileNotFoundError as e:
        raise HTTPException(409, {"code": "model_missing", "message": str(e), "model": mm._meta(entry)})
    except Exception as e:
        D.log_error("inference", e)
        raise HTTPException(500, "Analysis failed. See System Monitoring for details.")
    path = config.UPLOAD_DIR / f"{scan_id}.png"
    path.write_bytes(pp.to_png_bytes(img))
    with D.get_db() as db:
        db.execute("INSERT INTO scans(id,user_id,patient_ref,modality,model_id,filename,image_path,quality_json,result_json,latency_ms,created_at) "
                   "VALUES(?,?,?,?,?,?,?,?,?,?,?)", (scan_id, u["id"], patient_ref or None, modality, model_id, Path(file.filename or "").name[:100],
                   str(path), json.dumps(quality), json.dumps(result), result["latency_ms"], D.now()))
        D.audit(db, u["id"], "scan_analyzed", f"{scan_id} {model_id}")
        r = _get_scan(db, scan_id, u)
    return _scan_row(r, True)


@router.get("/api/scans")
def list_scans(q: str = "", modality: str = "", status: str = "", date_from: str = "", date_to: str = "",
               page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=100), u=Depends(current_user)):
    where, args = [], []
    if u["role"] != "admin": where.append("s.user_id=?"); args.append(u["id"])
    if q: where.append("(s.id LIKE ? OR s.patient_ref LIKE ? OR s.result_json LIKE ?)"); args += [f"%{q}%"] * 3
    if modality: where.append("s.modality=?"); args.append(modality)
    if status == "no_report": where.append("r.id IS NULL")
    elif status: where.append("r.review_status=?"); args.append(status)
    if date_from: where.append("s.created_at>=?"); args.append(date_from)
    if date_to: where.append("s.created_at<=?"); args.append(date_to + "T23:59:59")
    w = ("WHERE " + " AND ".join(where)) if where else ""
    with D.get_db() as db:
        total = db.execute(f"SELECT COUNT(*) FROM scans s LEFT JOIN reports r ON r.scan_id=s.id {w}", args).fetchone()[0]
        rows = db.execute(SCAN_SQL + f"{w} ORDER BY s.created_at DESC LIMIT ? OFFSET ?", args + [page_size, (page - 1) * page_size]).fetchall()
    return {"total": total, "page": page, "page_size": page_size, "items": [_scan_row(r) for r in rows]}


@router.get("/api/scans/{scan_id}")
def get_scan(scan_id: str, u=Depends(current_user)):
    with D.get_db() as db:
        return _scan_row(_get_scan(db, scan_id, u), True)


@router.get("/api/scans/{scan_id}/image/{kind}")
def scan_image(scan_id: str, kind: str, u=Depends(current_user)):
    files = {"original": config.UPLOAD_DIR / f"{scan_id}.png", "preprocessed": config.OUTPUT_DIR / "heatmaps" / f"{scan_id}_preprocessed.png",
             "heatmap": config.OUTPUT_DIR / "heatmaps" / f"{scan_id}_heatmap.png", "overlay": config.OUTPUT_DIR / "heatmaps" / f"{scan_id}_overlay.png"}
    if kind not in files:
        raise HTTPException(404, "Unknown image kind")
    with D.get_db() as db:
        _get_scan(db, scan_id, u)   # authorisation (also blocks path traversal: id must exist in DB)
    if not files[kind].exists():
        raise HTTPException(404, f"{kind} image not available for this scan")
    return FileResponse(files[kind], media_type="image/png")


@router.get("/api/scans/{scan_id}/heatmap")
def heatmap(scan_id: str, u=Depends(current_user)):
    return scan_image(scan_id, "heatmap", u)


@router.get("/api/scans/{scan_id}/segmentation")
def segmentation(scan_id: str, u=Depends(current_user)):
    with D.get_db() as db:
        _get_scan(db, scan_id, u)
    raise HTTPException(501, "Segmentation is not available: no trained segmentation model (needs pixel-level annotations).")


# ---------- reports ----------
def _report_out(r):
    c = json.loads(r["content_json"])
    return {"id": r["id"], "scan_id": r["scan_id"], "review_status": r["review_status"], "reviewed_at": r["reviewed_at"],
            "review_comment": r["review_comment"], "created_at": r["created_at"], "content": c}


@router.post("/api/reports/generate", status_code=201)
def generate_report(b: ReportIn, u=Depends(current_user)):
    with D.get_db() as db:
        s = _get_scan(db, b.scan_id, u)
        ex = db.execute("SELECT * FROM reports WHERE scan_id=?", (b.scan_id,)).fetchone()
        if ex:
            return _report_out(ex)
        rid = "RPT-" + uuid.uuid4().hex[:10].upper()
        sc = {"id": s["id"], "modality": s["modality"], "patient_ref": s["patient_ref"], "quality": json.loads(s["quality_json"] or "{}")}
        content = rg.build_report(sc, json.loads(s["result_json"]), rid)
        db.execute("INSERT INTO reports(id,scan_id,user_id,content_json,created_at) VALUES(?,?,?,?,?)", (rid, b.scan_id, s["user_id"], json.dumps(content), D.now()))
        db.execute("INSERT INTO notifications(user_id,message,created_at) VALUES(?,?,?)", (s["user_id"], f"Report {rid} generated and awaiting human review.", D.now()))
        D.audit(db, u["id"], "report_generated", rid)
        return _report_out(db.execute("SELECT * FROM reports WHERE id=?", (rid,)).fetchone())


def _get_report(db, rid, u):
    r = db.execute("SELECT * FROM reports WHERE id=?", (rid,)).fetchone()
    if not r or (u["role"] != "admin" and r["user_id"] != u["id"]):
        raise HTTPException(404, "Report not found")
    return r


@router.get("/api/reports")
def list_reports(q: str = "", status: str = "", u=Depends(current_user)):
    where, args = [], []
    if u["role"] != "admin": where.append("user_id=?"); args.append(u["id"])
    if status: where.append("review_status=?"); args.append(status)
    if q: where.append("(id LIKE ? OR scan_id LIKE ? OR content_json LIKE ?)"); args += [f"%{q}%"] * 3
    w = ("WHERE " + " AND ".join(where)) if where else ""
    with D.get_db() as db:
        return [_report_out(r) for r in db.execute(f"SELECT * FROM reports {w} ORDER BY created_at DESC", args)]


@router.get("/api/reports/{rid}")
def get_report(rid: str, u=Depends(current_user)):
    with D.get_db() as db:
        return _report_out(_get_report(db, rid, u))


@router.patch("/api/reports/{rid}/review")
def review(rid: str, b: ReviewIn, u=Depends(current_user)):
    with D.get_db() as db:
        _get_report(db, rid, u)
        db.execute("UPDATE reports SET review_status=?, reviewed_by=?, reviewed_at=?, review_comment=? WHERE id=?",
                   (b.status, u["id"], D.now(), b.comment, rid))
        D.audit(db, u["id"], "report_reviewed", f"{rid}={b.status}")
        return _report_out(db.execute("SELECT * FROM reports WHERE id=?", (rid,)).fetchone())


@router.get("/api/reports/{rid}/download")
def download_report(rid: str, u=Depends(current_user)):
    with D.get_db() as db:
        r = _get_report(db, rid, u)
    out = config.OUTPUT_DIR / "reports" / f"{rid}.pdf"
    ov = config.OUTPUT_DIR / "heatmaps" / f"{r['scan_id']}_overlay.png"
    pdf_export.export_pdf(json.loads(r["content_json"]), dict(r), out, ov)
    return FileResponse(out, media_type="application/pdf", filename=f"{rid}.pdf")


# ---------- dashboard / notifications / audit ----------
@router.get("/api/dashboard/stats")
def stats(u=Depends(current_user)):
    own, a = ("", []) if u["role"] == "admin" else ("WHERE user_id=?", [u["id"]])
    with D.get_db() as db:
        c = lambda sql, args=a: db.execute(sql, args).fetchone()[0]
        total = c(f"SELECT COUNT(*) FROM scans {own}")
        by_mod = {m: c(f"SELECT COUNT(*) FROM scans {own + (' AND' if own else 'WHERE')} modality=?", a + [m]) for m in ("chest_xray", "brain_mri")}
        rep = c(f"SELECT COUNT(*) FROM reports {own}")
        pend = c(f"SELECT COUNT(*) FROM reports {own + (' AND' if own else 'WHERE')} review_status='pending_review'")
        days = [dict(r) for r in db.execute(f"SELECT substr(created_at,1,10) day, COUNT(*) n FROM scans {own} GROUP BY day ORDER BY day DESC LIMIT 14", a)][::-1]
        recent = [_scan_row(r) for r in db.execute(SCAN_SQL + (f"WHERE s.user_id=? " if own else "") + "ORDER BY s.created_at DESC LIMIT 6", a)]
    ms = mm.list_models()
    return {"total_scans": total, "chest_xray": by_mod["chest_xray"], "brain_mri": by_mod["brain_mri"], "completed": total,
            "pending_reviews": pend, "reports": rep, "models_available": sum(m["weights_present"] for m in ms), "models_total": len(ms),
            "activity": days, "recent": recent}


@router.get("/api/notifications")
def notifications(u=Depends(current_user)):
    with D.get_db() as db:
        return [dict(r) for r in db.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 20", (u["id"],))]


@router.post("/api/notifications/read")
def read_notifications(u=Depends(current_user)):
    with D.get_db() as db:
        db.execute("UPDATE notifications SET read=1 WHERE user_id=?", (u["id"],))
    return {"ok": True}


@router.get("/api/audit-logs")
def audit_logs(limit: int = Query(100, le=500), _=Depends(admin_only)):
    with D.get_db() as db:
        return [dict(r) for r in db.execute("SELECT a.*, u.email FROM audit_logs a LEFT JOIN users u ON u.id=a.user_id ORDER BY a.id DESC LIMIT ?", (limit,))]
