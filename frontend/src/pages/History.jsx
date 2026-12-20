import { useState } from "react";
import { Link } from "react-router-dom";
import { Card, Badge, useAsync, modLabel, statusBadge, Alert } from "../components/ui.jsx";
import { api } from "../services/api.js";

export default function History() {
  const [f, setF] = useState({ q: "", modality: "", status: "", date_from: "", date_to: "" }); const [page, setPage] = useState(1);
  const [{ data, error, loading }] = useAsync(() => api.scans({ ...f, page, page_size: 10 }), [JSON.stringify(f), page]);
  const set = (k) => (e) => { setPage(1); setF({ ...f, [k]: e.target.value }); };
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;
  return (
    <div className="stack"><div className="page-head"><h1>Scan History</h1></div>
      <Card><div className="grid history-filters">
        <input placeholder="Search scan ID, patient ref, finding…" value={f.q} onChange={set("q")} />
        <select value={f.modality} onChange={set("modality")}><option value="">All modalities</option><option value="chest_xray">Chest X-ray</option><option value="brain_mri">Brain MRI</option></select>
        <select value={f.status} onChange={set("status")}><option value="">All statuses</option><option value="no_report">No report</option><option value="pending_review">Pending review</option><option value="approved">Approved</option><option value="rejected">Rejected</option><option value="needs_changes">Needs changes</option></select>
        <input type="date" value={f.date_from} onChange={set("date_from")} /><input type="date" value={f.date_to} onChange={set("date_to")} /></div></Card>
      {error && <Alert kind="error">{error.message}</Alert>}
      <Card><div className="table-wrap"><table><thead><tr><th>Scan ID</th><th>Modality</th><th>Date</th><th>Model</th><th>Predicted findings</th><th>Review</th><th>Report</th><th></th></tr></thead><tbody>
        {data?.items.map((r) => { const [k, t] = statusBadge(r.review_status); return <tr key={r.id}><td>{r.id}</td><td>{modLabel(r.modality)}</td><td>{r.created_at.slice(0, 16).replace("T", " ")}</td><td>{r.model_id}</td><td>{r.findings.join(", ") || "None above threshold"}</td><td><Badge kind={k}>{t}</Badge></td><td>{r.report_id || "—"}</td>
          <td className="row"><Link className="btn ghost sm" to={`/scan/${r.id}`}>View</Link>{r.report_id && <button className="btn ghost sm" onClick={() => api.download(`/api/reports/${r.report_id}/download`, r.report_id + ".pdf")}>PDF</button>}</td></tr>; })}
        {!loading && !data?.items.length && <tr><td colSpan="8" className="muted">No scans match.</td></tr>}</tbody></table></div>
        <div className="row" style={{ justifyContent: "space-between", marginTop: 12 }}><span className="tiny">{data?.total ?? 0} scans</span><div className="row"><button className="btn ghost sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>Prev</button><span className="tiny">Page {page} / {pages}</span><button className="btn ghost sm" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button></div></div></Card></div>
  );
}
