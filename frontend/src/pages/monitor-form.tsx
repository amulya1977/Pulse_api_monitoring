import { ArrowLeft, Bell, Globe2, SlidersHorizontal } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Feedback } from "../components/ui/status";
import { api, type Monitor, type MonitorInput } from "../lib/api";
import { errorMessage } from "../lib/ui";

interface Initial { monitor?: Monitor; demoUrl?: string }

export function MonitorFormPage() {
  const { id } = useParams();
  const [params] = useSearchParams();
  const demo = params.get("demo") === "1";
  const [initial, setInitial] = useState<Initial | null>(id || demo ? null : {});
  const [error, setError] = useState<string | null>(null);
  const back = id ? "/monitors/" + id : "/";

  useEffect(() => {
    let cancelled = false;
    const request = id ? api.detail(id).then(({ monitor }) => ({ monitor }))
      : demo ? api.demo().then(({ url }) => ({ demoUrl: url })) : Promise.resolve({});
    request.then((data) => { if (!cancelled) setInitial(data); })
      .catch((failure) => { if (!cancelled) setError(errorMessage(failure)); });
    return () => { cancelled = true; };
  }, [id, demo]);

  return <div className="page form-page">
    <Link className="back-link" to={back}><ArrowLeft size={16} /> {id ? "Monitor details" : "Monitors"}</Link>
    <header className="page-heading"><div><h1>{id ? "Edit monitor" : "New monitor"}</h1>
      <p>Choose an endpoint, a check interval, and where alerts should go.</p></div></header>
    <Feedback message={error} />
    {initial ? <MonitorForm initial={initial} back={back} /> : !error && <p>Loading settings…</p>}
  </div>;
}

function MonitorForm({ initial, back }: { initial: Initial; back: string }) {
  const { monitor, demoUrl } = initial;
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    const fields = new FormData(event.currentTarget);
    const webhook = String(fields.get("slack_webhook") ?? "").trim();
    const data: MonitorInput = {
      name: String(fields.get("name") ?? ""), url: String(fields.get("url") ?? ""),
      interval_seconds: Number(fields.get("interval_seconds")), timeout_ms: Number(fields.get("timeout_ms")),
      expected_status: Number(fields.get("expected_status")), failure_threshold: Number(fields.get("failure_threshold")),
      certificate_warning_days: Number(fields.get("certificate_warning_days")),
      enabled: fields.has("enabled"), public: fields.has("public"),
      alert_email: String(fields.get("alert_email") ?? "").trim() || null,
    };
    if (webhook) data.slack_webhook = webhook;
    else if (fields.has("remove_webhook")) data.slack_webhook = null;

    try {
      const saved = await api.save(data, monitor?.id);
      navigate("/monitors/" + saved.id);
    } catch (error) {
      setError(errorMessage(error));
      setBusy(false);
    }
  }

  return <form className="monitor-form" onSubmit={submit}>
    <section className="card form-card">
      <h2><Globe2 size={19} /> Endpoint</h2>
      <label>Display name<input name="name" maxLength={100} required defaultValue={monitor?.name ?? (demoUrl ? "Demo checkout" : "")} placeholder="Checkout API" /></label>
      <label>Endpoint URL<input type="url" name="url" maxLength={2048} required defaultValue={monitor?.url ?? demoUrl} placeholder="https://api.example.com/health" /></label>
      <label className="checkbox"><input type="checkbox" name="enabled" defaultChecked={monitor?.enabled ?? true} /> Enable scheduled checks</label>
      <label className="checkbox"><input type="checkbox" name="public" defaultChecked={monitor?.public ?? Boolean(demoUrl)} /> Show on public status page</label>
    </section>
    <section className="card form-card">
      <h2><SlidersHorizontal size={19} /> Check settings</h2>
      <div className="form-grid">
        <label>Interval (seconds)<input type="number" name="interval_seconds" min={15} max={86400} required defaultValue={monitor?.interval_seconds ?? (demoUrl ? 15 : 60)} /></label>
        <label>Timeout (ms)<input type="number" name="timeout_ms" min={250} max={10000} required defaultValue={monitor?.timeout_ms ?? 2000} /></label>
        <label>Expected HTTP status<input type="number" name="expected_status" min={100} max={599} required defaultValue={monitor?.expected_status ?? 200} /></label>
        <label>Consecutive failures to alert<input type="number" name="failure_threshold" min={1} max={10} required defaultValue={monitor?.failure_threshold ?? 2} /></label>
      </div>
    </section>
    <section className="card form-card">
      <h2><Bell size={19} /> Notifications</h2>
      <label>Slack webhook<input type="password" name="slack_webhook" autoComplete="off" maxLength={500}
        placeholder={monitor?.slack_configured ? "Webhook saved · enter a replacement" : "https://hooks.slack.com/services/…"} /></label>
      {monitor?.slack_configured && <label className="checkbox"><input type="checkbox" name="remove_webhook" /> Remove saved Slack webhook</label>}
      <div className="form-grid">
        <label>Alert email<input type="email" name="alert_email" defaultValue={monitor?.alert_email ?? ""} placeholder="oncall@example.com" /></label>
        <label>Certificate warning (days)<input type="number" name="certificate_warning_days" min={1} max={90} required defaultValue={monitor?.certificate_warning_days ?? 14} /></label>
      </div>
    </section>
    <Feedback message={error} />
    <div className="button-row"><Button type="submit" disabled={busy}>{monitor ? "Save changes" : "Create monitor"}</Button>
      <Button variant="outline" asChild><Link to={back}>Cancel</Link></Button></div>
  </form>;
}
