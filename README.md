# Pulse API Monitoring

Pulse watches HTTP endpoints on a schedule. Add your checkout API, specify the expected HTTP status and timeout, and close the dashboard. Celery continues checking it in the background. If enough checks fail in a row, Pulse opens an incident and sends Slack and/or email alerts. The first successful check resolves the incident and queues recovery alerts.

## Run locally

Install Docker with the Compose plugin. From the repository root on Windows:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Open [the dashboard](http://localhost:8080) and create an account with a password of at least 12 characters. The web service binds to loopback by default. PostgreSQL and Redis run on the Compose network. Alembic applies migrations before the app and worker start.

Add a public HTTP(S) endpoint, choose its expected status, and save. The first check is due immediately. A monitor can stay pending for a few seconds while Beat dispatches the job. Enable **Show on public status page** to publish that monitor. The sidebar opens your account's shareable page.

### Slack and email

Paste a Slack incoming webhook in the monitor settings. To enable email, set `RESEND_API_KEY` and `RESEND_FROM_EMAIL` in `.env`, run `docker compose up -d`, and add a recipient to the monitor. The sender must be authorized in Resend. Delivery results appear on the monitor details page.

### Controlled outage demo

1. Set `DEMO_ENABLED=true` in `.env` and run `docker compose up -d`. From **Monitors**, select **Add demo monitor** and save. The preset is a 15-second interval, a 2-second timeout, two consecutive failures, and a public status page entry.
2. Wait for a successful check and open the monitor details and its public page in separate tabs. Set the demo to **Slow · 1.2 s** and wait for a scheduled check. The response-time chart will rise while the monitor stays operational.
3. Set **Outage · 503**. One failed check shows Degraded. The second opens an incident. The public page shows the disruption and the alert delivery log records one downtime alert per configured channel.
4. Set **Healthy · 200**. The next successful check resolves the incident, restores the public page, and generates a recovery alert per configured channel. Turn off demo mode before exposing the instance. The demo endpoint state is shared within the instance.

### Verify the retry behavior

From `backend/` with Python 3.12 installed:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m pytest -k scheduled_outage -v
```

The test dispatches six scheduled checks, executes each worker task twice with the same check ID, and executes each alert task twice. It verifies one incident, one downtime and one recovery delivery for each configured channel, and the public status transitions. Local tests default to a temporary SQLite database. GitHub Actions exercises PostgreSQL migrations, tests Celery job delivery with Redis, and type-checks and builds the frontend.

## How the pieces fit

| Process | Responsibility |
| --- | --- |
| FastAPI and SQLAlchemy | Handle sessions, monitor settings, history, and the public status API |
| Celery Beat | Trigger the check dispatcher and alert dispatcher every five seconds |
| Redis | Broker check and alert jobs to the worker |
| Celery worker and HTTPX | Run HTTP checks, evaluate incidents, and deliver alerts |
| PostgreSQL and Alembic | Persist configuration, check jobs and results, incidents, and alert delivery state |
| React, TypeScript, Vite, Tailwind, shadcn/ui, and Recharts | Render the authenticated dashboard and standalone public page |

PostgreSQL keeps one pending check per monitor and one open incident per monitor. A completed check and its incident transition and alert records commit together. Pending checks can be re-queued if publication fails or a worker exits. Alert rows are unique per monitor, event, and channel. Resend retries use a stable idempotency key within [the Resend retry window](https://resend.com/changelog/idempotency-keys). Slack sends are claimed before delivery. If Slack's outcome is ambiguous, Pulse displays **Uncertain** and leaves the decision to resend to the operator, since the webhook cannot deduplicate requests.

Thirty-day uptime is the percentage of completed checks that passed in the rolling window. Daily bars aggregate checks by UTC date and show days without data in gray. Latency percentiles use successful checks in that window. The response-time chart includes failed attempts. Older check data remains available in PostgreSQL. Changing a monitor's target or check conditions starts a fresh failure streak while keeping its existing history.

For HTTPS, Pulse verifies the certificate and checks its expiry roughly twice a day while the monitor is active. It sends one warning per configured channel for a given certificate expiry date after the certificate enters the warning window.

## Single-host deployment

For a live deployment, run Compose on one EC2 host behind a TLS reverse proxy. Set `COOKIE_SECURE=true`, configure a unique `POSTGRES_PASSWORD` before the first database start, create your account, then set `ALLOW_REGISTRATION=false`. Leave demo mode disabled. Keep the Compose web port bound to loopback when the reverse proxy runs on the host, and expose HTTPS through the EC2 security group. Back up the PostgreSQL volume.

The monitor runner accepts public HTTP(S) destinations. It validates DNS results, connects to the validated address, preserves the original TLS hostname, and does not follow redirects. The local demo allows only its configured endpoint. Open signup is intended for local setup.
