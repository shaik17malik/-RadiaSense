// Centralised API client: base URL from VITE_API_URL, bearer token, timeouts, friendly errors.
const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
export const getToken = () => sessionStorage.getItem("rs_token");
export const setToken = (t) => (t ? sessionStorage.setItem("rs_token", t) : sessionStorage.removeItem("rs_token"));

export class ApiError extends Error { constructor(msg, status, detail) { super(msg); this.status = status; this.detail = detail; } }

async function req(path, { method = "GET", body, form, timeout = 20000, raw = false } = {}) {
  const ctl = new AbortController(); const t = setTimeout(() => ctl.abort(), timeout);
  const headers = {}; if (getToken()) headers.Authorization = "Bearer " + getToken();
  if (body) headers["Content-Type"] = "application/json";
  try {
    const r = await fetch(BASE + path, { method, headers, body: form || (body ? JSON.stringify(body) : undefined), signal: ctl.signal });
    if (r.status === 401 && getToken()) { setToken(null); window.dispatchEvent(new Event("rs-logout")); }
    if (!r.ok) {
      let d = null; try { d = (await r.json()).detail; } catch {}
      const msg = typeof d === "string" ? d : d?.message || (Array.isArray(d) ? d.map((x) => x.msg).join("; ") : `Request failed (${r.status})`);
      throw new ApiError(msg, r.status, d);
    }
    return raw ? r : r.json();
  } catch (e) {
    if (e instanceof ApiError) throw e;
    throw new ApiError(e.name === "AbortError" ? "The server took too long to respond." : "Cannot reach the backend. Is it running on " + BASE + "?", 0);
  } finally { clearTimeout(t); }
}

export const api = {
  base: BASE,
  health: () => req("/health", { timeout: 4000 }),
  login: (email, password) => req("/api/auth/login", { method: "POST", body: { email, password } }),
  me: () => req("/api/auth/me"),
  setPrefs: (p) => req("/api/auth/me/preferences", { method: "PATCH", body: p }),
  changePassword: (b) => req("/api/auth/change-password", { method: "POST", body: b }),
  stats: () => req("/api/dashboard/stats"),
  models: () => req("/api/models"),
  modelReadiness: (id) => req(`/api/models/${id}/readiness`),
  system: () => req("/api/system/status"),
  audit: () => req("/api/audit-logs"),
  users: () => req("/api/users"),
  createUser: (b) => req("/api/users", { method: "POST", body: b }),
  setActive: (id, active) => req(`/api/users/${id}/active?active=${active}`, { method: "PATCH" }),
  analyze: (fd) => req("/api/scans/analyze", { method: "POST", form: fd, timeout: 180000 }),
  scans: (p) => req("/api/scans?" + new URLSearchParams(Object.entries(p).filter(([, v]) => v !== "" && v != null))),
  scan: (id) => req(`/api/scans/${id}`),
  reports: (p = {}) => req("/api/reports?" + new URLSearchParams(Object.entries(p).filter(([, v]) => v))),
  genReport: (scan_id) => req("/api/reports/generate", { method: "POST", body: { scan_id } }),
  review: (id, status, comment) => req(`/api/reports/${id}/review`, { method: "PATCH", body: { status, comment } }),
  notifications: () => req("/api/notifications"),
  readNotifications: () => req("/api/notifications/read", { method: "POST" }),
  async blob(path) { const r = await req(path, { raw: true, timeout: 60000 }); return r.blob(); },
  async download(path, filename) {
    const url = URL.createObjectURL(await this.blob(path)); const a = document.createElement("a");
    a.href = url; a.download = filename; a.click(); setTimeout(() => URL.revokeObjectURL(url), 2000);
  },
};
