import type { Day } from "../../lib/api";
import { percent } from "../../lib/ui";

export function UptimeStrip({ days }: { days: Day[] }) {
  return <div className="uptime-strip" role="list" aria-label="Daily uptime in UTC">
    {days.map((day) => {
      const tone = day.uptime === null ? "unknown" : day.uptime === 100 ? "ok" : day.uptime === 0 ? "bad" : "mixed";
      const label = day.date + " · " + (day.checks ? percent(day.uptime) + " · " + day.checks + " checks" : "No checks");
      return <span key={day.date} className={"uptime-cell " + tone} title={label} aria-label={label} role="listitem" />;
    })}
  </div>;
}
