import { Link } from "react-router-dom";
import { Card, Stat, Bars, Badge, useAsync, modLabel, statusBadge, Alert } from "../components/ui.jsx";
import { api } from "../services/api.js";

export default function Dashboard() {
  const [{ data: s, error }] = useAsync(api.stats); const [{ data: sys }] = useAsync(api.system);
  if (error) return <Alert kind="error">{error.message}</Alert>;
  if (!s) return <div className="muted">Loading…</div>;
  return (
    <div className="stack">
      <div className="page-head"><h1>Dashboard</h1><span className="muted">Live statistics from your RadiaSense database</span></div>
      {s.models_available === 0 && <Alert kind="warn">No trained medical models found yet. The app works, but scan analysis needs trained weights — see <Link to="/models">Model Performance</Link> for exact training steps.</Alert>}
      <div className="grid g4"><Stat label="Total scans" value={s.total_scans} /><Stat label="Chest X-ray scans" value={s.chest_xray} /><Stat label="Brain MRI scans" value={s.brain_mri} /><Stat label="Completed analyses" value={s.completed} /></div>
      <div className="grid g4"><Stat label="Pending reviews" value={s.pending_reviews} /><Stat label="Reports generated" value={s.reports} /><Stat label="Models available" value={`${s.models_available} / ${s.models_total}`} /><Stat label="Avg latency" value={sys?.avg_latency_ms ? sys.avg_latency_ms + " ms" : "—"} /></div>
      <div className="grid g21">
        <Card title="Scan activity (last 14 days with scans)"><Bars data={s.activity} labelKey="day" valueKey="n" /></Card>
        <Card title="Quick actions"><div className="stack"><Link className="btn" to="/new">New scan</Link><br /><Link className="btn ghost" to="/history">Scan history</Link><br /><Link className="btn ghost" to="/reports">Clinical reports</Link></div></Card>
      </div>
      <Card title="Recent scans"><div className="table-wrap"><table><thead><tr><th>Scan</th><th>Modality</th><th>Top model output</th><th>Review</th><th>Date</th></tr></thead><tbody>
        {s.recent.map((r) => { const [k, t] = statusBadge(r.review_status); return <tr key={r.id}><td><Link to={`/scan/${r.id}`}>{r.id}</Link></td><td>{modLabel(r.modality)}</td><td>{r.top.label} ({r.top.score.toFixed(2)})</td><td><Badge kind={k}>{t}</Badge></td><td>{r.created_at.slice(0, 16).replace("T", " ")}</td></tr>; })}
        {!s.recent.length && <tr><td colSpan="5" className="muted">No scans yet.</td></tr>}</tbody></table></div></Card>
      <Card title="System status"><div className="row"><Badge kind="green">API ok</Badge><Badge kind={sys?.torch_installed ? "green" : "red"}>PyTorch {sys?.torch_installed ? "installed" : "missing"}</Badge><Badge>{sys?.gpu_available ? "GPU" : "CPU only"}</Badge><Badge kind="gray">External AI: disabled</Badge></div></Card>
    </div>
  );
}
