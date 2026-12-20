import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./context/Auth.jsx";
import Layout from "./components/Layout.jsx";
import Login from "./pages/Login.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import NewScan from "./pages/NewScan.jsx";
import ScanDetail from "./pages/ScanDetail.jsx";
import History from "./pages/History.jsx";
import Reports from "./pages/Reports.jsx";
import Models from "./pages/Models.jsx";
import System from "./pages/System.jsx";
import Settings from "./pages/Settings.jsx";

export default function App() {
  const { user, loading } = useAuth();
  if (loading) return <div className="center-screen muted">Loading…</div>;
  if (!user) return <Routes><Route path="*" element={<Login />} /></Routes>;
  const admin = user.role === "admin";
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/new" element={<NewScan />} />
        <Route path="/chest" element={<NewScan fixed="chest_xray" />} />
        <Route path="/brain" element={<NewScan fixed="brain_mri" />} />
        <Route path="/scan/:id" element={<ScanDetail />} />
        <Route path="/history" element={<History />} />
        <Route path="/reports" element={<Reports />} />
        <Route path="/models" element={<Models />} />
        {admin && <Route path="/system" element={<System />} />}
        <Route path="/settings" element={<Settings />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
