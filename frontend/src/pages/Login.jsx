import { useState } from "react";
import { useAuth } from "../context/Auth.jsx";
import { api } from "../services/api.js";
import { Logo } from "../components/Layout.jsx";
import { Alert } from "../components/ui.jsx";

export default function Login() {
  const { login } = useAuth();
  const [f, setF] = useState({ email: "", password: "" });
  const [show, setShow] = useState(false); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault(); setErr("");
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(f.email)) return setErr("Enter a valid email address.");
    setBusy(true);
    try {
      await login(f.email, f.password);
    } catch (e2) { setErr(e2.message); } finally { setBusy(false); }
  };
  return (
    <div className="login">
      <div className="login-art"><Logo size={40} /><h1>Intelligent Imaging.<br />Explainable Insights.</h1><p>AI-assisted review of chest X-rays and brain MRI with Grad-CAM explanations and human-reviewed preliminary reports.</p><p className="tiny" style={{ color: "#cfd8ff" }}>Educational research prototype — not clinically validated.</p></div>
      <div className="login-form"><form className="login-box" onSubmit={submit}>
        <h1>Sign in</h1><p className="muted">RadiaSense workspace</p>
        {err && <Alert kind="error">{err}</Alert>}
        <label>Email</label><input type="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} required autoFocus />
        <label>Password</label><div className="row" style={{ flexWrap: "nowrap" }}><input type={show ? "text" : "password"} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} required /><button type="button" className="btn ghost sm" onClick={() => setShow(!show)}>{show ? "Hide" : "Show"}</button></div>
        <button className="btn" style={{ width: "100%", marginTop: 18 }} disabled={busy}>{busy ? "Please wait…" : "Sign in"}</button>
        <div className="card" style={{ marginTop: 18 }}><b>Local demo accounts</b><div className="tiny">radiologist@radiasense.local / Demo@1234<br />admin@radiasense.local / Admin@1234<br />(local demo only — change before any shared deployment)</div></div>
      </form></div>
    </div>
  );
}
