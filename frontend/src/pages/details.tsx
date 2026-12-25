import { ArrowLeft, Clock3, ExternalLink, Pencil, ShieldCheck, Trash2 } from "lucide-react";
import { lazy, Suspense, useCallback, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { UptimeStrip } from "../components/charts/uptime";
import { Button } from "../components/ui/button";
import { Feedback, StatusPill } from "../components/ui/status";
import { api, type User } from "../lib/api";
import { usePoll } from "../lib/use-poll";
import { errorMessage, monitorStatus, ms, percent, time } from "../lib/ui";

const LatencyChart = lazy(() => import("../components/charts/latency").then((module) => ({ default: module.LatencyChart })));

export function DetailsPage({ user }: { user: User }) {
  const { id = "" } = useParams();
  const load = useCallback(() => api.detail(id), [id]);
  const { data, error } = usePoll(load);
  const navigate = useNavigate();
  const [deleting, setDeleting] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  async function remove() {
    setDeleting(true);
    try {
      await api.remove(id);
      navigate("/");
    } catch (error) {
      setFailure(errorMessage(error));
      setDeleting(false);
    }
  }

  if (!data) return <div className="page"><Link className="back-link" to="/"><ArrowLeft size={16} /> Monitors</Link>
    <Feedback message={error} />{!error && <p>Loading monitor…</p>}</div>;

  const { monitor, summary, checks, incidents, notifications } = data;
  const certificate = monitor.certificate_expires_at;
  const expiring = certificate && Date.parse(certificate) - Date.now() <= monitor.certificate_warning_days * 86400000;

  return <div className="page">
    <Link className="back-link" to="/"><ArrowLeft size={16} /> Monitors</Link>
    <header className="page-heading">
      <div><div className="heading-inline"><h1>{monitor.name}</h1><StatusPill status={monitorStatus(monitor)} /></div><p className="break-anywhere">{monitor.url}</p></div>
      <div className="button-row">
        {monitor.public && <Button asChild variant="outline"><Link to={"/status/" + user.status_slug} target="_blank" rel="noreferrer"><ExternalLink size={16} /> Public page</Link></Button>}
        <Button asChild variant="outline"><Link to={"/monitors/" + id + "/edit"}><Pencil size={16} /> Edit monitor</Link></Button>
      </div>
    </header>
    <Feedback message={failure || error} />
    <div className="metrics detail-metrics">
      {[["30-day uptime", percent(summary.uptime)], ["p50 latency", ms(summary.p50_ms)],
        ["p95 latency", ms(summary.p95_ms)], ["p99 latency", ms(summary.p99_ms)]].map(([label, value]) => (
        <section key={label} className="card metric"><div><p>{label}</p><strong>{value}</strong></div></section>
      ))}
    </div>
    <div className="detail-grid">
      <section className="card">
        <div className="section-heading"><div><h2>Response time</h2><p>{checks.length ? "Most recent " + checks.length + (checks.length === 1 ? " check." : " checks.") : "Recent HTTP checks."}</p></div></div>
        <Suspense fallback={<div className="empty-inline">Loading response times…</div>}><LatencyChart checks={checks} /></Suspense>
      </section>
      <section className="card detail-side">
        <div><h2>30-day availability</h2><p>{summary.total_checks} completed checks in the rolling window.</p></div>
        <UptimeStrip days={summary.days} />
        <div className="spread muted"><span>29 days ago</span><span>Today · UTC</span></div>
        <div className="info-line"><Clock3 size={17} /><div><strong>Every {monitor.interval_seconds} seconds</strong>
          <p>HTTP {monitor.expected_status} · timeout {ms(monitor.timeout_ms)}</p></div></div>
        {monitor.url.startsWith("https:") && <div className={"info-line" + (expiring ? " warning" : "")}><ShieldCheck size={17} />
          <div><strong>{expiring ? "Certificate expiring soon" : "HTTPS certificate"}</strong>
            <p>{certificate ? "Expires " + time(certificate) : "Waiting for a verified certificate"}</p></div>
        </div>}
      </section>
    </div>
    <section className="card">
      <div className="section-heading"><div><h2>Incidents</h2><p>Opens after {monitor.failure_threshold} consecutive {monitor.failure_threshold === 1 ? "failure" : "failures"}.</p></div></div>
      {incidents.length === 0 ? <div className="empty-inline">No incidents recorded.</div> :
        <div className="record-list">{incidents.map((incident) => <article key={incident.id}>
          <div><strong>{incident.reason}</strong><p>Started {time(incident.started_at)}</p></div>
          <div>{incident.resolved_at ? <span className="muted">{incident.resolution?.replaceAll("_", " ")} · {time(incident.resolved_at)}</span>
            : <StatusPill status="down" />}</div>
        </article>)}</div>}
    </section>
    <section className="card">
      <div className="section-heading"><div><h2>Check history</h2><p>HTTP status and response time for recent checks.</p></div></div>
      {checks.length === 0 ? <div className="empty-inline">No completed checks yet.</div> :
        <div className="table-scroll"><table><thead><tr><th>Checked at</th><th>Result</th><th>HTTP</th><th>Latency</th><th>Details</th></tr></thead>
          <tbody>{checks.slice(0, 20).map((check) => <tr key={check.id}>
            <td>{time(check.checked_at)}</td><td><StatusPill status={check.success ? "healthy" : "down"} /></td>
            <td>{check.status_code ?? "—"}</td><td>{ms(check.latency_ms)}</td><td>{check.error ?? "—"}</td>
          </tr>)}</tbody></table></div>}
    </section>
    <section className="card">
      <div className="section-heading"><div><h2>Alert delivery</h2><p>Slack and email delivery attempts for this monitor.</p></div></div>
      {notifications.length === 0 ? <div className="empty-inline">No alerts queued.</div> :
        <div className="record-list">{notifications.map((notification) => <article key={notification.id}>
          <div><strong>{notification.message.split("\n")[0]}</strong>
            <p>{notification.channel} · {time(notification.delivered_at ?? notification.created_at)}</p></div>
          <div><strong className="capitalize">{notification.state}</strong>{notification.last_error && <p>{notification.last_error}</p>}</div>
        </article>)}</div>}
    </section>
    <Button variant="danger" className="self-start" disabled={deleting}
      onClick={() => { if (window.confirm("Remove this monitor and stop future checks?")) void remove(); }}>
      <Trash2 size={16} /> Remove monitor
    </Button>
  </div>;
}
