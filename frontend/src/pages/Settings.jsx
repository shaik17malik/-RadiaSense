import { useState } from "react";
import { Card, Alert, useAsync } from "../components/ui.jsx";
import { useAuth } from "../context/Auth.jsx";
import { api } from "../services/api.js";
export default function Settings() {
  const { user, logout, theme, setTheme } = useAuth();
  const [pw, setPw] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const [msg, setMsg] = useState(null);
  const [{ data: m }] = useAsync(api.models); const [prefs, setPrefs] = useState(user.preferences || {});
  const savePw = async (e) => {
    e.preventDefault(); setMsg(null);
    if (!pw.current_password || !pw.new_password || !pw.confirm_password) return setMsg({ k: "error", t: "All password fields are required." });
    if (pw.new_password !== pw.confirm_password) return setMsg({ k: "error", t: "New passwords do not match." });
    if (pw.new_password.length < 8) return setMsg({ k: "error", t: "New password must be at least 8 characters." });
    try {
      await api.changePassword({ current_password: pw.current_password, new_password: pw.new_password });
      setMsg({ k: "ok", t: "Password changed successfully." });
      setPw({ current_password: "", new_password: "", confirm_password: "" });
    } catch (x) { setMsg({ k: "error", t: x.status === 400 ? "Current password is incorrect." : x.message }); }
  };
  const savePref = (k, v) => { const p = { ...prefs, [k]: v }; setPrefs(p); api.setPrefs(p); };
  const opts = (mod) => (m?.models || []).filter((x) => x.modality === mod);
  return (
    <div className="stack"><div className="page-head"><h1>Settings & Profile</h1></div>
      <div className="grid g2"><Card title="Account Information"><div><b>Name:</b> {user.name || "Not available"}</div><div><b>Email:</b> {user.email || "Not available"}</div><div><b>Role:</b> {user.role || "Not available"}</div><button className="btn ghost sm" style={{ marginTop: 12 }} onClick={logout}>Logout</button></Card>
        <Card title="Appearance & model preferences"><label>Theme</label><select value={theme} onChange={(e) => setTheme(e.target.value)}><option value="light">Light</option><option value="dark">Dark</option></select>
          <label>Preferred chest X-ray model</label><select value={prefs.default_model_chest || ""} onChange={(e) => savePref("default_model_chest", e.target.value)}><option value="">Auto (first available)</option>{opts("chest_xray").map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select>
          <label>Preferred brain MRI model</label><select value={prefs.default_model_brain || ""} onChange={(e) => savePref("default_model_brain", e.target.value)}><option value="">Auto (first available)</option>{opts("brain_mri").map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select></Card>
        <Card title="Change Password"><form onSubmit={savePw}>{msg && <Alert kind={msg.k}>{msg.t}</Alert>}<label>Current Password</label><input type="password" required autoComplete="current-password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} /><label>New Password</label><input type="password" required minLength={8} autoComplete="new-password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} /><label>Confirm New Password</label><input type="password" required minLength={8} autoComplete="new-password" value={pw.confirm_password} onChange={(e) => setPw({ ...pw, confirm_password: e.target.value })} /><button className="btn" style={{ marginTop: 14 }}>Update Password</button></form></Card>
        <Card title="Privacy"><ul style={{ margin: 0, paddingLeft: 18 }}><li>Uploaded images are stored locally and re-encoded to PNG (metadata stripped).</li><li>External AI (Gemini) is <b>disabled</b>; no image leaves this machine.</li><li>Use pseudonymous patient reference IDs only.</li><li>RadiaSense is not HIPAA-certified.</li></ul></Card></div></div>
  );
}
