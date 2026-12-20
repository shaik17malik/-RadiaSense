import { createContext, useContext, useEffect, useState, useCallback } from "react";
import { api, getToken, setToken } from "../services/api.js";
const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null); const [loading, setLoading] = useState(!!getToken());
  const [theme, setThemeState] = useState(localStorage.getItem("rs_theme") || "light");
  useEffect(() => { document.documentElement.dataset.theme = theme; localStorage.setItem("rs_theme", theme); }, [theme]);
  const logout = useCallback(() => { setToken(null); setUser(null); }, []);
  useEffect(() => {
    window.addEventListener("rs-logout", logout);
    if (getToken()) api.me().then(setUser).catch(logout).finally(() => setLoading(false));
    return () => window.removeEventListener("rs-logout", logout);
  }, [logout]);
  const login = async (email, pw) => { const r = await api.login(email, pw); setToken(r.access_token); setUser(await api.me()); };
  const setTheme = (t) => { setThemeState(t); if (user) api.setPrefs({ ...user.preferences, theme: t }).catch(() => {}); };
  return <Ctx.Provider value={{ user, loading, login, logout, theme, setTheme }}>{children}</Ctx.Provider>;
}
