import type { Status } from "../../lib/api";
import { labels } from "../../lib/ui";

export function StatusPill({ status }: { status: Status }) {
  return <span className={"status status-" + status}><span className="status-dot" />{labels[status]}</span>;
}

export function Feedback({ message }: { message: string | null }) {
  return message ? <p role="alert" className="feedback">{message}</p> : null;
}
