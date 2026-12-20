import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Card, Badge, Alert, useAsync, statusBadge } from "../components/ui.jsx";
import { api } from "../services/api.js";

export default function Reports() {
  const [sp] = useSearchParams(); const [q, setQ] = useState(""); const [status, setStatus] = useState(""); const [sel, setSel] = useState(sp.get("open"));
  const [{ data, error }, reload] = useAsync(() => api.reports({ q, status }), [q, status]);
  const [comment, setComment] = useState(""); const [msg, setMsg] = useState(null);
  const cur = data?.find((r) => r.id === sel); useEffect(() => { setComment(cur?.review_comment || ""); setMsg(null); }, [sel]);
  const review = async (st) => { try { await api.review(cur.id, st, comment); setMsg({ k: "ok", t: "Review saved (recorded under your account)." }); reload(); } catch (e) { setMsg({ k: "error", t: e.message }); } };
  const c = cur?.content;
  return (
    <div className="stack"><div className="page-head"><h1>Clinical Reports</h1><span className="muted">Preliminary, AI-generated, structured from model output. Requires human review.</span></div>
      {error && <Alert kind="error">{error.message}</Alert>}
      <div className="grid g2" style={{ gridTemplateColumns: "1fr 1.4fr" }}>
        <Card title="Reports"><div className="row"><input placeholder="Search…" value={q} onChange={(e) => setQ(e.target.value)} style={{ flex: 1 }} /><select style={{ width: 150 }} value={status} onChange={(e) => setStatus(e.target.value)}><option value="">All</option><option value="pending_review">Pending</option><option value="approved">Approved</option><option value="rejected">Rejected</option><option value="needs_changes">Needs changes</option></select></div>
          <div style={{ marginTop: 10 }}>{data?.map((r) => { const [k, t] = statusBadge(r.review_status); return <div key={r.id} className="note" style={{ cursor: "pointer", background: r.id === sel ? "var(--active-bg)" : "", borderRadius: 8 }} onClick={() => setSel(r.id)}><b>{r.id}</b> <Badge kind={k}>{t}</Badge><div className="tiny">{r.content.modality} · scan {r.scan_id} · {r.created_at.slice(0, 10)}</div></div>; })}{data && !data.length && <div className="muted pad">No reports yet. Open a scan result and click “Generate Report”.</div>}</div></Card>
        <Card title={cur ? "Preview — " + cur.id : "Preview"} action={cur && <div className="row"><button className="btn ghost sm" onClick={() => api.download(`/api/reports/${cur.id}/download`, cur.id + ".pdf")}>Download PDF</button><button className="btn ghost sm" onClick={() => window.print()}>Print</button></div>}>
          {!cur ? <div className="muted">Select a report.</div> : <div className="stack">
            <div className="tiny">{c.modality} · {c.model} · {c.generated_at}{c.patient_ref ? " · ref " + c.patient_ref : ""}</div>
            <div><b>Impression</b><p style={{ margin: "4px 0" }}>{c.impression}</p></div>
            <div><b>AI-generated findings</b><ul style={{ margin: "4px 0" }}>{c.findings.map((f) => <li key={f}>{f}</li>)}</ul><div className="tiny">{c.score_note}</div></div>
            <div><b>Explainability</b><p style={{ margin: "4px 0" }}>{c.explainability}</p></div><div><b>Segmentation</b><p style={{ margin: "4px 0" }}>{c.segmentation}</p></div>
            <div><b>Limitations</b><p style={{ margin: "4px 0" }}>{c.limitations}</p></div><Alert kind="warn">{c.disclaimer}</Alert>
            <div><b>Human review</b> <Badge kind={statusBadge(cur.review_status)[0]}>{statusBadge(cur.review_status)[1]}</Badge>{cur.reviewed_at && <span className="tiny"> · {cur.reviewed_at.slice(0, 16).replace("T", " ")}</span>}
              <textarea rows="3" placeholder="Review comment / annotation" value={comment} onChange={(e) => setComment(e.target.value)} style={{ marginTop: 8 }} />
              <div className="row" style={{ marginTop: 8 }}><button className="btn sm" onClick={() => review("approved")}>Approve</button><button className="btn ghost sm" onClick={() => review("needs_changes")}>Needs changes</button><button className="btn ghost sm" onClick={() => review("rejected")}>Reject</button></div>
              {msg && <div style={{ marginTop: 8 }}><Alert kind={msg.k}>{msg.t}</Alert></div>}</div></div>}</Card></div></div>
  );
}
