import { useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { Card, Alert, Badge, AuthImg, useAsync, modLabel } from "../components/ui.jsx";
import { api } from "../services/api.js";

export default function ScanDetail() {
  const { id } = useParams(); const nav = useNavigate();
  const [{ data: s, error }] = useAsync(() => api.scan(id), [id]);
  const [view, setView] = useState("overlay"); const [opacity, setOpacity] = useState(0.5); const [zoom, setZoom] = useState(1); const [busy, setBusy] = useState(false); const [msg, setMsg] = useState(null);
  if (error) return <Alert kind="error">{error.message}</Alert>;
  if (!s) return <div className="muted">Loading…</div>;
  const r = s.result, g = r.gradcam, base = `/api/scans/${id}/image/`;
  const report = async () => { setBusy(true); try { const rep = await api.genReport(id); nav("/reports?open=" + rep.id); } catch (e) { setMsg(e.message); setBusy(false); } };
  return (
    <div className="stack">
      <div className="page-head row"><div><h1>{modLabel(s.modality)} result · {s.id}</h1><span className="muted">{r.model_name} · {s.latency_ms} ms · {s.created_at.slice(0, 16).replace("T", " ")}{s.patient_ref ? " · ref " + s.patient_ref : ""}</span></div><div className="spacer" />
        <button className="btn" onClick={report} disabled={busy}>{s.report_id ? "Open report" : "Generate Report"}</button></div>
      {msg && <Alert kind="error">{msg}</Alert>}
      <Alert kind="warn">{r.score_note} Heatmaps are explanations of model behaviour, not tumor boundaries or confirmation of disease.</Alert>
      <div className="grid g21">
        <Card title="Explainable AI viewer" action={<div className="tabs" style={{ margin: 0 }}>{["original", "preprocessed", "heatmap", "overlay"].map((v) => <button key={v} className={"tab" + (view === v ? " on" : "")} onClick={() => setView(v)} disabled={!g.available && v !== "original"}>{v[0].toUpperCase() + v.slice(1)}</button>)}</div>}>
          <div className="viewer"><div className="stackimg" style={{ transform: `scale(${zoom})` }}>
            {view === "overlay" ? <><AuthImg path={base + "original"} alt="original" /><AuthImg path={base + "heatmap"} alt="heatmap" style={{ opacity, mixBlendMode: "normal" }} /></> : <AuthImg path={base + view} alt={view} />}
          </div></div>
          <div className="row" style={{ marginTop: 12 }}>
            {view === "overlay" && <label className="row" style={{ margin: 0 }}>Opacity <input type="range" min="0" max="1" step="0.05" value={opacity} onChange={(e) => setOpacity(+e.target.value)} style={{ width: 140 }} /></label>}
            <label className="row" style={{ margin: 0 }}>Zoom <input type="range" min="1" max="3" step="0.1" value={zoom} onChange={(e) => setZoom(+e.target.value)} style={{ width: 120 }} /></label>
            <button className="btn ghost sm" disabled={!g.available && view !== "original"} onClick={() => api.download(base + (view === "overlay" ? "overlay" : view), `${id}_${view}.png`)}>Download image</button>
          </div>
          {g.available ? <><div className="legend" style={{ marginTop: 14 }} /><div className="row tiny" style={{ justifyContent: "space-between" }}><span>Weaker contribution</span><span>Stronger contribution</span></div><p className="tiny">Target class: <b>{g.target_class}</b>. {g.explanation}</p></> : <Alert kind="info">Grad-CAM unavailable: {g.reason}</Alert>}
        </Card>
        <div className="stack">
          <Card title="AI findings"><p style={{ margin: "0 0 8px" }}>{r.task === "multilabel" ? (r.positives.length ? <>Flagged: <b>{r.positives.join(", ")}</b></> : "No label above its validation threshold") : <>Top category: <b>{r.top.label}</b> {r.top.status === "uncertain" && <Badge kind="amber">uncertain</Badge>}</>}</p>
            {r.predictions.map((p) => <div className="score-row" key={p.label}><span>{p.label}</span><div className="meter"><i className={p.status === "positive" ? "pos" : p.status === "uncertain" ? "unc" : ""} style={{ width: p.score * 100 + "%" }} /></div><span className="tiny">{p.score.toFixed(2)}</span></div>)}
            {r.uncertain.length > 0 && <div className="tiny">Borderline (uncertain): {r.uncertain.join(", ")}</div>}</Card>
          <Card title="Image quality"><div className="tiny">{s.quality.width}×{s.quality.height}px · {s.quality.size_kb} KB · contrast σ {s.quality.contrast_std}</div>{s.quality.warnings.map((w) => <div key={w} className="tiny">⚠ {w}</div>)}<div className="tiny">{s.quality.modality_check}</div></Card>
          <Card title="Segmentation"><Alert kind="info">{r.segmentation.reason}</Alert></Card>
          <Link to="/history" className="muted">← Back to history</Link>
        </div>
      </div>
    </div>
  );
}
