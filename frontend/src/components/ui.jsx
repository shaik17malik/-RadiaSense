import { useEffect, useState } from "react";
import { api } from "../services/api.js";

export const Card = ({ title, action, children, className = "" }) => (
  <section className={"card " + className}>{(title || action) && <div className="card-head"><h3>{title}</h3>{action}</div>}{children}</section>);
export const Stat = ({ label, value, sub }) => <div className="card stat"><div className="muted">{label}</div><div className="big">{value}</div>{sub && <div className="tiny">{sub}</div>}</div>;
export const Alert = ({ kind = "info", children }) => <div className={"alert " + kind}>{children}</div>;
export const Badge = ({ kind = "gray", children }) => <span className={"badge " + kind}>{children}</span>;
export const fmt = (n, d = 3) => (n == null ? "Not Evaluated" : typeof n === "number" ? n.toFixed(d) : n);
export const modLabel = (m) => (m === "chest_xray" ? "Chest X-ray" : m === "brain_mri" ? "Brain MRI" : m);
export const statusBadge = (s) => ({ pending_review: ["amber", "Pending review"], approved: ["green", "Approved"], rejected: ["red", "Rejected"], needs_changes: ["amber", "Needs changes"] }[s] || ["gray", s || "No report"]);

export function useAsync(fn, deps = []) {
  const [s, set] = useState({ data: null, error: null, loading: true });
  useEffect(() => { let on = true; set((x) => ({ ...x, loading: true })); fn().then((data) => on && set({ data, error: null, loading: false })).catch((error) => on && set({ data: null, error, loading: false })); return () => { on = false; }; }, deps);
  return [s, () => fn().then((data) => set({ data, error: null, loading: false }))];
}

export function AuthImg({ path, alt, className, style }) {
  const [src, setSrc] = useState(null); const [err, setErr] = useState(false);
  useEffect(() => { let url; setSrc(null); setErr(false); api.blob(path).then((b) => { url = URL.createObjectURL(b); setSrc(url); }).catch(() => setErr(true)); return () => url && URL.revokeObjectURL(url); }, [path]);
  if (err) return <div className="img-missing">Image not available</div>;
  return src ? <img src={src} alt={alt} className={className} style={style} draggable={false} /> : <div className="img-missing">Loading…</div>;
}

export function Bars({ data, labelKey, valueKey }) {
  const max = Math.max(1, ...data.map((d) => d[valueKey]));
  if (!data.length) return <div className="muted pad">No data yet</div>;
  return <div className="bars">{data.map((d) => <div key={d[labelKey]} className="bar-col" title={`${d[labelKey]}: ${d[valueKey]}`}><div className="bar" style={{ height: (d[valueKey] / max) * 100 + "%" }} /><span className="tiny">{String(d[labelKey]).slice(5)}</span></div>)}</div>;
}
