import { useState } from "react";
import { Card, Badge, Alert, Stat, useAsync } from "../components/ui.jsx";
import { api } from "../services/api.js";
export default function System() {
  const [{ data: s, error }] = useAsync(api.system); const [{ data: logs }] = useAsync(api.audit); const [{ data: users }, reload] = useAsync(api.users);
  const [form, setForm] = useState({ name: "", email: "", password: "", role: "radiologist" });
  const [message, setMessage] = useState(null);
  const submit = async (e) => {
    e.preventDefault(); setMessage(null);
    if (form.password.length < 8) return setMessage({ kind: "error", text: "Password must be at least 8 characters." });
    try {
      await api.createUser(form);
      setMessage({ kind: "ok", text: `${form.role === "admin" ? "Admin" : "Radiologist"} account created.` });
      setForm({ name: "", email: "", password: "", role: "radiologist" });
      reload();
    } catch (x) { setMessage({ kind: "error", text: x.message }); }
  };
  if (error) return <Alert kind="error">{error.message}</Alert>; if (!s) return <div className="muted">Loading…</div>;
  return (
    <div className="stack"><div className="page-head"><h1>System & User Management</h1><span className="muted">Administrator view</span></div>
      <div className="grid g4"><Stat label="API" value={s.api} sub={`v${s.version} · up ${s.uptime_s}s`} /><Stat label="Compute" value={s.gpu_available ? "GPU" : "CPU"} sub={`PyTorch ${s.torch_installed ? "installed" : "missing"} · Python ${s.python}`} /><Stat label="Models ready" value={`${s.models_available}/${s.models_total}`} /><Stat label="Avg / max latency" value={s.avg_latency_ms ? `${s.avg_latency_ms} / ${s.max_latency_ms} ms` : "—"} /></div>
      <Card title="User Management"><div className="tabs" aria-label="Account type"><button type="button" className={"tab " + (form.role === "radiologist" ? "on" : "")} onClick={() => setForm({ ...form, role: "radiologist" })}>Add Radiologist</button><button type="button" className={"tab " + (form.role === "admin" ? "on" : "")} onClick={() => setForm({ ...form, role: "admin" })}>Add Admin</button></div>
        <form onSubmit={submit}>
          {message && <Alert kind={message.kind}>{message.text}</Alert>}
          <label>Full name</label><input required minLength={2} maxLength={80} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <label>Email</label><input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <label>Password</label><input type="password" required minLength={8} maxLength={128} autoComplete="new-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          <button className="btn" style={{ marginTop: 14 }}>{form.role === "admin" ? "Create Admin" : "Create Radiologist"}</button>
        </form>
      </Card>
      <Card title="Recent errors">{s.recent_errors.length ? s.recent_errors.map((e) => <div key={e.id} className="note tiny">{e.created_at} · {e.source} · {e.message}</div>) : <div className="muted">No errors recorded.</div>}</Card>
      <Card title="Users"><table><thead><tr><th>Email</th><th>Role</th><th>Status</th><th></th></tr></thead><tbody>{users?.map((u) => <tr key={u.id}><td>{u.email}</td><td>{u.role}</td><td><Badge kind={u.active ? "green" : "red"}>{u.active ? "active" : "disabled"}</Badge></td><td><button className="btn ghost sm" onClick={() => api.setActive(u.id, !u.active).then(reload).catch((e) => alert(e.message))}>{u.active ? "Disable" : "Enable"}</button></td></tr>)}</tbody></table></Card>
      <Card title="Audit log"><div className="table-wrap"><table><thead><tr><th>Time</th><th>User</th><th>Action</th><th>Detail</th></tr></thead><tbody>{logs?.map((l) => <tr key={l.id}><td>{l.created_at.replace("T", " ")}</td><td>{l.email || "—"}</td><td>{l.action}</td><td>{l.detail}</td></tr>)}</tbody></table></div></Card></div>
  );
}
