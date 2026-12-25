export type Status = "healthy" | "degraded" | "down" | "pending" | "paused";

export interface User {
  email: string;
  status_slug: string;
  demo_enabled: boolean;
}

export interface MonitorInput {
  name: string;
  url: string;
  interval_seconds: number;
  timeout_ms: number;
  expected_status: number;
  failure_threshold: number;
  enabled: boolean;
  public: boolean;
  slack_webhook?: string | null;
  alert_email: string | null;
  certificate_warning_days: number;
}

export interface Monitor extends Omit<MonitorInput, "slack_webhook"> {
  id: string;
  status: Status;
  last_checked_at: string | null;
  certificate_expires_at: string | null;
  slack_configured: boolean;
}

export interface Day {
  date: string;
  uptime: number | null;
  checks: number;
}

export interface Summary {
  uptime: number | null;
  total_checks: number;
  p50_ms: number | null;
  p95_ms: number | null;
  p99_ms: number | null;
  days: Day[];
}

export interface Check {
  id: string;
  checked_at: string;
  success: boolean;
  status_code: number | null;
  latency_ms: number | null;
  error: string | null;
}

export interface PublicIncident {
  id: string;
  started_at: string;
  resolved_at: string | null;
}

export interface Incident extends PublicIncident {
  reason: string;
  resolution: string | null;
}

export interface Notification {
  id: string;
  channel: string;
  message: string;
  state: string;
  created_at: string;
  delivered_at: string | null;
  last_error: string | null;
}

export interface Detail {
  monitor: Monitor;
  summary: Summary;
  checks: Check[];
  incidents: Incident[];
  notifications: Notification[];
}

export interface PublicComponent {
  id: string;
  name: string;
  status: Status;
  uptime: number | null;
  days: Day[];
  incidents: PublicIncident[];
}

export type DemoMode = "healthy" | "slow" | "outage";
export interface DemoSettings { mode: DemoMode; url: string }

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function request<T>(path: string, method = "GET", body?: object): Promise<T> {
  const response = await fetch("/api" + path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (response.status === 204) return undefined as T;
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const detail = payload?.detail;
    const message = Array.isArray(detail)
      ? detail.map((part) => part.loc.at(-1) + " — " + part.msg).join(". ")
      : detail;
    throw new ApiError(response.status, message || "Request failed (" + response.status + ")");
  }
  return response.json();
}

export const api = {
  me: () => request<User>("/auth/me"),
  authenticate: (mode: "login" | "register", email: string, password: string) =>
    request<User>("/auth/" + mode, "POST", { email, password }),
  logout: () => request<void>("/auth/logout", "POST"),
  monitors: () => request<Monitor[]>("/monitors"),
  detail: (id: string) => request<Detail>("/monitors/" + id),
  save: (data: MonitorInput, id?: string) => id
    ? request<Monitor>("/monitors/" + id, "PUT", data)
    : request<Monitor>("/monitors", "POST", data),
  remove: (id: string) => request<void>("/monitors/" + id, "DELETE"),
  publicStatus: (slug: string) => request<{ components: PublicComponent[] }>("/status/" + encodeURIComponent(slug)),
  demo: () => request<DemoSettings>("/demo/settings"),
  setDemo: (mode: DemoMode) => request<DemoSettings>("/demo/settings", "PUT", { mode }),
};
