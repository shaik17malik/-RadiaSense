"""Evaluates every trained checkpoint on the held-out TEST split and writes <weights>.metrics.json (read by the dashboard).
Metrics for models that were never trained stay 'Not Evaluated'."""
import json, time, numpy as np, pandas as pd, torch
from PIL import Image
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, roc_auc_score, confusion_matrix
from _common import PROC
from backend import config
from backend.services import model_manager as mm, preprocessing as pp

for e in mm.REGISTRY:
    p = config.MODEL_DIR / e["file"]
    if not p.exists(): print(f"{e['id']}: no weights, skipped"); continue
    csv = PROC / ("chest_splits.csv" if e["modality"] == "chest_xray" else "brain_splits.csv")
    if not csv.exists(): print(f"{e['id']}: split file missing"); continue
    model, ck = mm.load_model(e["id"]); labels = ck["labels"]
    df = pd.read_csv(csv); df = df[df.split == "test"]
    if ck.get("quick_mode"): df = df.head(200)
    P, Y, lat = [], [], []
    for _, r in df.iterrows():
        x = torch.from_numpy(pp.to_model_array(Image.open(r["path"]))).unsqueeze(0); t0 = time.perf_counter()
        with torch.no_grad(): o = model(x)[0]
        lat.append((time.perf_counter() - t0) * 1000)
        P.append((torch.sigmoid(o) if ck["task"] == "multilabel" else torch.softmax(o, 0)).numpy())
        Y.append(r[labels].values.astype(int) if ck["task"] == "multilabel" else labels.index(r["label"]))
    P, Y = np.array(P), np.array(Y)
    m = {"split": "test", "n_test": len(df), "n_train": ck.get("n_train"), "quick_mode": ck.get("quick_mode", False), "avg_latency_ms": round(float(np.mean(lat)), 1),
         "model_size_mb": round(p.stat().st_size / 1e6, 1), "history": ck.get("history", []), "dice": None, "iou": None, "bleu4": None}
    if ck["task"] == "multiclass":
        pred = P.argmax(1); pr, rc, f1, _ = precision_recall_fscore_support(Y, pred, average="macro", zero_division=0)
        m.update(accuracy=accuracy_score(Y, pred), precision=pr, recall=rc, f1=f1, labels=labels, confusion_matrix=confusion_matrix(Y, pred).tolist())
        try: m["auroc"] = roc_auc_score(Y, P, multi_class="ovr")
        except Exception: m["auroc"] = None
    else:
        thr = np.array(ck["thresholds"]); pred = (P >= thr).astype(int)
        pr, rc, f1, _ = precision_recall_fscore_support(Y, pred, average="macro", zero_division=0)
        aucs = [roc_auc_score(Y[:, j], P[:, j]) for j in range(len(labels)) if 0 < Y[:, j].sum() < len(Y)]
        m.update(accuracy=float((pred == Y).mean()), precision=pr, recall=rc, f1=f1, auroc=float(np.mean(aucs)) if aucs else None,
                 note="accuracy = per-label element-wise accuracy; precision/recall/F1 = macro over labels")
    p.with_suffix(".metrics.json").write_text(json.dumps(m, indent=2, default=float)); print(e["id"], {k: m.get(k) for k in ("accuracy", "f1", "auroc")})
