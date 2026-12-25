import { Activity, ArrowUpRight, CircleAlert, CircleCheck, FlaskConical, Globe2, Plus, Radio } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Feedback, StatusPill } from "../components/ui/status";
import { api, type DemoMode, type User } from "../lib/api";
import { usePoll } from "../lib/use-poll";
import { errorMessage, monitorStatus, time } from "../lib/ui";

const demoModes: { mode: DemoMode; label: string }[] = [
  { mode: "healthy", label: "Healthy · 200" },
  { mode: "slow", label: "Slow · 1.2 s" },
  { mode: "outage", label: "Outage · 503" },
];

function DemoControls() {
  const { data, error, refresh } = usePoll(api.demo);
  const [saving, setSaving] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  async function change(mode: DemoMode) {
    setSaving(true);
    setFailure(null);
    try {
      await api.setDemo(mode);
      refresh();
    } catch (error) {
      setFailure(errorMessage(error));
    } finally {
      setSaving(false);
    }
  }

  return <section className="card demo-card" aria-label="Demo endpoint">
    <div className="section-heading">
      <div><h2><FlaskConical size={18} /> Demo endpoint</h2><p>Change what the endpoint returns on its next check.</p></div>
      {data && <Button variant="outline" asChild><Link to="/monitors/new?demo=1">Add demo monitor <Plus size={16} /></Link></Button>}
    </div>
    <Feedback message={failure || error} />
    {data && <div className="button-row">
      {demoModes.map(({ mode, label }) => <Button key={mode} disabled={saving}
        variant={data.mode === mode ? "primary" : "outline"} aria-pressed={data.mode === mode}
        onClick={() => void change(mode)}>{label}</Button>)}
    </div>}
  </section>;
}

export function Dashboard({ user }: { user: User }) {
  const { data, error } = usePoll(api.monitors);
  const monitors = data ?? [];
  const healthy = monitors.filter((monitor) => monitorStatus(monitor) === "healthy").length;
  const down = monitors.filter((monitor) => monitorStatus(monitor) === "down").length;
  const metrics = [
    { label: "Total monitors", value: monitors.length, Icon: Activity, tone: "violet" },
    { label: "Operational", value: healthy, Icon: CircleCheck, tone: "green" },
    { label: "Active incidents", value: down, Icon: CircleAlert, tone: "red" },
  ];

  return <div className="page">
    <header className="page-heading">
      <div><h1>Monitors</h1><p>Track availability and response time across your endpoints.</p></div>
      <Button asChild><Link to="/monitors/new"><Plus size={18} /> New monitor</Link></Button>
    </header>
    <Feedback message={error} />
    {data && <div className="metrics">
      {metrics.map(({ label, value, Icon, tone }) => <section key={label} className="card metric">
        <span className={"metric-icon " + tone}><Icon size={19} /></span>
        <div><p>{label}</p><strong>{value}</strong></div>
      </section>)}
    </div>}
    <section className="card">
      <div className="section-heading"><div><h2>Endpoints</h2><p>Latest result for each monitor.</p></div>
        {monitors.some((monitor) => monitor.enabled) && <span className="live"><span /> Updates every 5 seconds</span>}
      </div>
      {!data && !error && <div className="empty-inline">Loading monitors…</div>}
      {data?.length === 0 && <div className="empty-state">
        <span className="metric-icon violet"><Radio size={23} /></span>
        <h3>No monitors yet</h3><p>Add an HTTP endpoint to start collecting results.</p>
        <Button variant="outline" asChild><Link to="/monitors/new"><Plus size={16} /> Add your first monitor</Link></Button>
      </div>}
      {monitors.length > 0 && <div className="table-scroll"><table>
        <thead><tr><th>Endpoint</th><th>Status</th><th>Interval</th><th>Last check</th><th><span className="sr-only">Monitor details</span></th></tr></thead>
        <tbody>{monitors.map((monitor) => <tr key={monitor.id}>
          <td><Link className="endpoint-link" to={"/monitors/" + monitor.id}>{monitor.name}</Link><small className="endpoint-url">{monitor.url}</small></td>
          <td><StatusPill status={monitorStatus(monitor)} /></td>
          <td>{monitor.interval_seconds} s</td>
          <td>{time(monitor.last_checked_at)}</td>
          <td>{monitor.public && <Globe2 size={16} className="inline-icon" aria-label="Public monitor" />}
            <Link className="icon-link" to={"/monitors/" + monitor.id} aria-label={"Open " + monitor.name}><ArrowUpRight size={17} /></Link>
          </td>
        </tr>)}</tbody>
      </table></div>}
    </section>
    {user.demo_enabled && <DemoControls />}
  </div>;
}
