import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Check } from "../../lib/api";
import { ms, time } from "../../lib/ui";

export function LatencyChart({ checks }: { checks: Check[] }) {
  const points = [...checks].reverse().map((check) => ({
    timestamp: new Date(check.checked_at).getTime(),
    latency: check.latency_ms,
  }));
  const tick = (value: number) => new Date(value).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });

  return points.length ? (
    <div className="chart" role="img" aria-label="Response time from recent checks">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={points} margin={{ left: 0, right: 14, top: 12, bottom: 3 }}>
          <defs>
            <linearGradient id="latency-fill" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stopColor="#6d52e9" stopOpacity={0.25} />
              <stop offset="100%" stopColor="#6d52e9" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid vertical={false} stroke="#ebeaf1" strokeDasharray="4 4" />
          <XAxis type="number" dataKey="timestamp" domain={["dataMin", "dataMax"]} tickFormatter={tick}
            minTickGap={44} tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
          <YAxis tickFormatter={ms} width={66} tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
          <Tooltip labelFormatter={(value) => time(new Date(Number(value)).toISOString())}
            formatter={(value) => [ms(Number(value)), "Response time"]} />
          <Area type="linear" dataKey="latency" stroke="#6d52e9" strokeWidth={2.5}
            fill="url(#latency-fill)" dot={points.length < 15} isAnimationActive={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  ) : <div className="empty-inline">Waiting for the first completed check.</div>;
}
