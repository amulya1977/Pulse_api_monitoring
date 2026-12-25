import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import { Layout } from "./components/layout";
import { Button } from "./components/ui/button";
import { api, ApiError, type User } from "./lib/api";
import { errorMessage } from "./lib/ui";
import { AuthPage } from "./pages/auth";
import { Dashboard } from "./pages/dashboard";
import { DetailsPage } from "./pages/details";
import { MonitorFormPage } from "./pages/monitor-form";
import { PublicStatusPage } from "./pages/public-status";
import "./style.css";

function MonitorDetails({ user }: { user: User }) {
  const { id } = useParams();
  return <DetailsPage key={id} user={user} />;
}

function MonitorSettings() {
  const location = useLocation();
  return <MonitorFormPage key={location.pathname + location.search} />;
}

function Workspace() {
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    api.me().then((session) => { if (active) setUser(session); })
      .catch((failure) => {
        if (!active) return;
        if (failure instanceof ApiError && failure.status === 401) setUser(null);
        else setError(errorMessage(failure));
      });
    return () => { active = false; };
  }, [attempt]);

  if (error) return <div className="page"><p role="alert">{error}</p><Button onClick={() => {
    setError(null);
    setAttempt((value) => value + 1);
  }}>Try again</Button></div>;
  if (user === undefined) return <p className="screen-loading">Loading Pulse…</p>;

  async function logout() {
    await api.logout();
    setUser(null);
  }

  return <Routes>
    <Route path="/login" element={user ? <Navigate to="/" replace /> : <AuthPage key="login" mode="login" onSignedIn={setUser} />} />
    <Route path="/register" element={user ? <Navigate to="/" replace /> : <AuthPage key="register" mode="register" onSignedIn={setUser} />} />
    {user && <Route element={<Layout user={user} onLogout={logout} />}>
      <Route index element={<Dashboard user={user} />} />
      <Route path="/monitors/new" element={<MonitorSettings />} />
      <Route path="/monitors/:id" element={<MonitorDetails user={user} />} />
      <Route path="/monitors/:id/edit" element={<MonitorSettings />} />
    </Route>}
    <Route path="*" element={<Navigate to={user ? "/" : "/login"} replace />} />
  </Routes>;
}

createRoot(document.getElementById("root")!).render(<StrictMode><BrowserRouter><Routes>
  <Route path="/status/:slug" element={<PublicStatusPage />} />
  <Route path="/*" element={<Workspace />} />
</Routes></BrowserRouter></StrictMode>);
