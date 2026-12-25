import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import type { Monitor, Status } from "./api";

export const cn = (...inputs: ClassValue[]) => twMerge(clsx(inputs));
export const monitorStatus = (monitor: Monitor) => monitor.enabled ? monitor.status : "paused";
export const labels: Record<Status, string> = {
  healthy: "Operational",
  degraded: "Degraded",
  down: "Down",
  pending: "Pending",
  paused: "Paused",
};
export const time = (value: string | null) => value
  ? new Date(value).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })
  : "—";
export const percent = (value: number | null) => value === null ? "—" : value.toFixed(2) + "%";
export const ms = (value: number | null) => value === null ? "—" : value + " ms";
export const errorMessage = (error: unknown) => error instanceof Error ? error.message : "Something went wrong.";
