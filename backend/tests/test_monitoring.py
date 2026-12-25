from datetime import timedelta
from uuid import uuid4

import httpx
from sqlalchemy import func, select

from app.config import settings
from app.db.models import Check, Incident, Monitor, Notification, now
from app.db.session import SessionLocal
from app.services.checks import CheckResult
from app.services.notifications import delivery
from app.workers import tasks


def register(client):
    response = client.post("/api/auth/register", json={
        "email": f"user-{uuid4().hex}@example.com", "password": "local-test-password",
    })
    assert response.status_code == 201, response.text
    assert "HttpOnly" in response.headers["set-cookie"]
    account = response.json()
    client.test_accounts.append(account['status_slug'])
    return account


def create_monitor(client, **overrides):
    response = client.post("/api/monitors", json={
        "name": "Checkout", "url": "https://example.com/checkout?private=token",
        "interval_seconds": 15, "public": True, **overrides,
    })
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_scheduled_outage_retries_create_one_incident_and_alert_per_channel(client, monkeypatch):
    account = register(client)
    monkeypatch.setattr(settings, "resend_api_key", "test")
    monkeypatch.setattr(settings, "resend_from_email", "pulse@example.com")
    monitor_id = create_monitor(
        client, slack_webhook="https://hooks.slack.com/services/T1/B1/TOKEN",
        alert_email="oncall@example.com",
    )
    scheduled, queued_alerts, sent = [], [], []
    measured = iter([
        CheckResult(True, 200, 100), CheckResult(True, 200, 1200),
        CheckResult(False, 503, 80, "Expected HTTP 200, received 503"),
        CheckResult(False, 503, 91, "Expected HTTP 200, received 503"),
        CheckResult(False, 503, 84, "Expected HTTP 200, received 503"),
        CheckResult(True, 200, 90),
    ])

    async def measure(_monitor):
        return next(measured), False, None

    def send(destination, message, key="slack"):
        sent.append((destination, message, key))
        return httpx.Response(200)

    monkeypatch.setattr(tasks, "measure", measure)
    monkeypatch.setattr(tasks.run_check, "delay", scheduled.append)
    monkeypatch.setattr(tasks.send_notification, "delay", queued_alerts.append)
    monkeypatch.setattr(delivery, "send_slack", send)
    monkeypatch.setattr(delivery, "send_email", send)

    def tick():
        with SessionLocal.begin() as db:
            db.get(Monitor, monitor_id).next_check_at = now() - timedelta(seconds=1)
        tasks.dispatch.run()
        check_id = scheduled.pop()
        tasks.run_check.run(check_id)
        tasks.run_check.run(check_id)

    def detail():
        return client.get(f"/api/monitors/{monitor_id}").json()

    def send_pending():
        tasks.dispatch_notifications.run()
        for key in list(queued_alerts):
            tasks.send_notification.run(key)
            tasks.send_notification.run(key)
        queued_alerts.clear()

    tick()
    assert detail()["monitor"]["status"] == "healthy"
    tick()
    assert detail()["summary"]["p95_ms"] == 1200
    tick()
    assert detail()["monitor"]["status"] == "degraded"
    assert not detail()["incidents"]
    tick()
    tick()
    outage = detail()
    assert outage["monitor"]["status"] == "down"
    assert len(outage["incidents"]) == 1
    assert outage["incidents"][0]["resolved_at"] is None
    assert len(outage["notifications"]) == 2
    send_pending()
    assert len(sent) == 2
    assert all("is down" in call[1] for call in sent)

    public_url = f"/api/status/{account['status_slug']}"
    public = client.get(public_url)
    assert public.json()["components"][0]["status"] == "down"
    assert "private=token" not in public.text and "TOKEN" not in public.text
    tick()
    send_pending()
    recovered = detail()
    assert len(recovered["incidents"]) == 1
    assert recovered["incidents"][0]["resolution"] == "recovered"
    assert recovered["monitor"]["status"] == "healthy"
    assert recovered["summary"]["uptime"] == 50
    assert len(recovered["checks"]) == 6
    assert len(sent) == 4
    assert all("recovered" in call[1] for call in sent[2:])
    assert all(item["state"] == "sent" for item in recovered["notifications"])
    assert client.get(public_url).json()["components"][0]["status"] == "healthy"

    with SessionLocal() as db:
        counts = [
            db.scalar(select(func.count()).select_from(model).where(model.monitor_id == monitor_id))
            for model in (Check, Incident, Notification)
        ]
    assert counts == [6, 1, 4]


def test_authenticated_ownership_and_public_visibility(client):
    assert client.get("/api/monitors").status_code == 401
    owner = register(client)
    private = create_monitor(client, public=False)
    assert client.get(f"/api/status/{owner['status_slug']}").json() == {"components": []}
    assert client.post("/api/auth/logout").status_code == 204
    register(client)
    for method in ("GET", "PUT", "DELETE"):
        arguments = {"json": {"name": "Other", "url": "https://example.com/"}} if method == "PUT" else {}
        assert client.request(method, f"/api/monitors/{private}", **arguments).status_code == 404


def test_certificate_warning_is_unique_for_the_same_expiry(client, monkeypatch):
    register(client)
    monitor_id = create_monitor(client, slack_webhook="https://hooks.slack.com/services/T1/B1/TOKEN")
    expiry = now() + timedelta(days=7)

    async def measure(_monitor):
        return CheckResult(True, 200, 90), True, expiry

    def run_scheduled(check_id):
        tasks.run_check.run(check_id)

    monkeypatch.setattr(tasks, "measure", measure)
    monkeypatch.setattr(tasks.run_check, "delay", run_scheduled)
    for _ in range(2):
        with SessionLocal.begin() as db:
            db.get(Monitor, monitor_id).next_check_at = now() - timedelta(seconds=1)
        tasks.dispatch.run()

    data = client.get(f"/api/monitors/{monitor_id}").json()
    assert data["monitor"]["certificate_expires_at"] is not None
    assert len(data["notifications"]) == 1
    assert "certificate expires soon" in data["notifications"][0]["message"]
