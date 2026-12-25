import { Activity, CircleAlert, CircleCheck, CircleMinus } from "lucide-react";
import { useCallback } from "react";
import { useParams } from "react-router-dom";
import { UptimeStrip } from "../components/charts/uptime";
import { Feedback, StatusPill } from "../components/ui/status";
import { api } from "../lib/api";
import { usePoll } from "../lib/use-poll";
import { percent, time } from "../lib/ui";

export function PublicStatusPage() {
  const { slug = "" } = useParams();
  const load = useCallback(() => api.publicStatus(slug), [slug]);
  const { data, error } = usePoll(load, 10000);
  const components = data?.components ?? [];
  const disrupted = components.some(({ status }) => status === "down" || status === "degraded");
  const live = components.length > 0 && components.every(({ status }) => status === "healthy");
  const Icon = live ? CircleCheck : disrupted ? CircleAlert : CircleMinus;

  return <main className="public-page">
    <div className="brand"><span className="brand-mark"><Activity size={21} /></span>Pulse</div>
    <h1>Service status</h1>
    <Feedback message={error} />
    {!data && !error && <p>Loading service status…</p>}
    {data && <>
      <div className={"status-banner " + (live ? "green" : disrupted ? "red" : "violet")}>
        <Icon size={25} /><strong>{live ? "All systems operational" : disrupted ? "Service disruption detected" : "Service status pending"}</strong>
      </div>
      <section className="card">
        <div className="section-heading"><div><h2>Services</h2><p>Availability over the last 30 days.</p></div></div>
        {components.length === 0 && <div className="empty-inline">No services are published yet.</div>}
        <div className="public-components">{components.map((component) => <article key={component.id}>
          <div className="spread"><h3>{component.name}</h3><StatusPill status={component.status} /></div>
          <UptimeStrip days={component.days} />
          <div className="spread muted"><span>29 days ago</span><span>{percent(component.uptime)} uptime</span><span>Today · UTC</span></div>
        </article>)}</div>
      </section>
      <section className="card">
        <div className="section-heading"><div><h2>Recent incidents</h2></div></div>
        {components.every((component) => component.incidents.length === 0) && <div className="empty-inline">No recent incidents.</div>}
        <div className="record-list">
          {components.flatMap((component) => component.incidents.map((incident) => ({ ...incident, name: component.name })))
            .sort((a, b) => b.started_at.localeCompare(a.started_at)).slice(0, 20).map((incident) => <article key={incident.id}>
              <div><strong>{incident.name}</strong><p>Started {time(incident.started_at)}</p></div>
              <div>{incident.resolved_at ? <span className="muted">Recovered {time(incident.resolved_at)}</span> : <StatusPill status="down" />}</div>
            </article>)}
        </div>
      </section>
    </>}
  </main>;
}
