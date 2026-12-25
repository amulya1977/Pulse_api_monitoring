import { Activity, ExternalLink, LayoutGrid, LogOut } from "lucide-react";
import { useState } from "react";
import { Link, Outlet } from "react-router-dom";
import type { User } from "../lib/api";
import { errorMessage } from "../lib/ui";
import { Button } from "./ui/button";
import { Feedback } from "./ui/status";

export function Layout({ user, onLogout }: { user: User; onLogout: () => Promise<void> }) {
  const [error, setError] = useState<string | null>(null);
  return <div className="workspace">
    <aside className="sidebar">
      <Link className="brand" to="/"><span className="brand-mark"><Activity size={21} /></span>Pulse</Link>
      <nav aria-label="Workspace">
        <Link className="navigation-item current" to="/"><LayoutGrid size={17} /> Monitors</Link>
        <Link className="navigation-item" to={"/status/" + user.status_slug} target="_blank" rel="noreferrer">
          <ExternalLink size={17} /> Status page
        </Link>
      </nav>
      <div className="account">
        <div className="avatar" aria-hidden="true">{user.email[0].toUpperCase()}</div>
        <span title={user.email}>{user.email}</span>
        <Button variant="ghost" aria-label="Sign out" title="Sign out"
          onClick={() => void onLogout().catch((error) => setError(errorMessage(error)))}><LogOut size={16} /></Button>
      </div>
    </aside>
    <main className="workspace-content">
      <Feedback message={error} />
      <Outlet />
    </main>
  </div>;
}
