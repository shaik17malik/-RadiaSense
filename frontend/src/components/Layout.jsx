import { NavLink, useLocation } from "react-router-dom";
import { useEffect, useState } from "react";
import { useAuth } from "../context/Auth.jsx";
import { api } from "../services/api.js";

const I = (d) => <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={d} /></svg>;
const ICONS = {
  dash: "M3 12l9-9 9 9M5 10v10h14V10", scan: "M12 5v14M5 12h14", chest: "M12 3v18M7 6c-3 2-4 7-3 12M17 6c3 2 4 7 3 12", brain: "M9 4a3 3 0 00-3 3 3 3 0 00-2 5 3 3 0 002 5 3 3 0 006 1V4a3 3 0 00-3 0zM15 4a3 3 0 013 3 3 3 0 012 5 3 3 0 01-2 5 3 3 0 01-6 1",
  hist: "M3 12a9 9 0 109-9M3 4v5h5M12 7v5l3 2", rep: "M7 3h8l4 4v14H7zM15 3v4h4M10 12h6M10 16h6", model: "M12 2l9 5v10l-9 5-9-5V7zM12 12l9-5M12 12v10M12 12L3 7",
  data: "M4 6c0-2 16-2 16 0s-16 2-16 0v12c0 2 16 2 16 0V6M4 12c0 2 16 2 16 0", sys: "M3 12h4l3-8 4 16 3-8h4", set: "M12 15a3 3 0 100-6 3 3 0 000 6zM19 12a7 7 0 00-.1-1.2l2-1.5-2-3.4-2.3 1a7 7 0 00-2-1.2L14.2 3h-4l-.4 2.7a7 7 0 00-2 1.2l-2.3-1-2 3.4 2 1.5a7 7 0 000 2.4l-2 1.5 2 3.4 2.3-1a7 7 0 002 1.2l.4 2.7h4l.4-2.7a7 7 0 002-1.2l2.3 1 2-3.4-2-1.5c.1-.4.1-.8.1-1.2z",
};
const NAV = [["/", "Dashboard", "dash"], ["/new", "New Scan", "scan"], ["/chest", "Chest X-Ray", "chest"], ["/brain", "Brain MRI", "brain"], ["/history", "Scan History", "hist"],
  ["/reports", "Clinical Reports", "rep"], ["/models", "Model Performance", "model"], ["/system", "System Monitoring", "sys", true], ["/settings", "Settings", "set"]];

export function Logo({ size = 30 }) {
  return <div className="logo"><svg width={size} height={size} viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="var(--accent)" /><path d="M7 16h5l2-6 4 12 2-6h5" stroke="#fff" strokeWidth="2.2" fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg><span>RadiaSense</span></div>;
}

export default function Layout({ children }) {
  const { user, logout, theme, setTheme } = useAuth();
  const [notes, setNotes] = useState([]); const [open, setOpen] = useState(false); const [menu, setMenu] = useState(false); const [health, setHealth] = useState(true);
  const loc = useLocation();
  useEffect(() => { setMenu(false); }, [loc.pathname]);
  useEffect(() => { const f = () => { api.notifications().then(setNotes).catch(() => {}); api.health().then(() => setHealth(true)).catch(() => setHealth(false)); }; f(); const t = setInterval(f, 20000); return () => clearInterval(t); }, [loc.pathname]);
  const unread = notes.filter((n) => !n.read).length;
  return (
    <div className="app">
      <aside className={"sidebar" + (menu ? " open" : "")}>
        <Logo />
        <nav>{NAV.filter((n) => !n[3] || user.role === "admin").map(([to, label, ic]) => (
          <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => "nav" + (isActive ? " active" : "")}>{I(ICONS[ic])}<span>{label}</span></NavLink>))}</nav>
        <div className="sidebar-foot"><div className="tiny">Educational research prototype.<br />Not for clinical use.</div></div>
      </aside>
      <div className="main">
        <header className="topbar">
          <button className="icon-btn burger" onClick={() => setMenu(!menu)} aria-label="Menu">☰</button>
          <div className={"pill " + (health ? "ok" : "bad")}>{health ? "● Backend connected" : "● Backend offline"}</div>
          <div className="spacer" />
          <button className="icon-btn" title="Toggle theme" onClick={() => setTheme(theme === "light" ? "dark" : "light")}>{theme === "light" ? "☾" : "☀"}</button>
          <div className="bell">
            <button className="icon-btn" onClick={() => { setOpen(!open); if (!open && unread) api.readNotifications().then(() => setNotes(notes.map((n) => ({ ...n, read: 1 })))); }} aria-label="Notifications">🔔{unread > 0 && <b className="dot">{unread}</b>}</button>
            {open && <div className="dropdown card">{notes.length ? notes.map((n) => <div key={n.id} className="note">{n.message}<div className="tiny">{n.created_at.slice(0, 16).replace("T", " ")}</div></div>) : <div className="muted pad">No notifications</div>}</div>}
          </div>
          <div className="profile"><div className="avatar">{user.name[0]}</div><div className="who"><b>{user.name}</b><span className="tiny">{user.role}</span></div><button className="btn ghost sm" onClick={logout}>Logout</button></div>
        </header>
        <main className="content">{children}</main>
        <footer className="footer">RadiaSense v0.1 · Educational research prototype — not clinically validated · AI findings require human review</footer>
      </div>
    </div>
  );
}
