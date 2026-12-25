from datetime import timedelta

import httpx
from sqlalchemy import select

from app.config import settings
from app.db.models import Notification, now
from app.db.session import SessionLocal
from app.services.notifications.email import send_email
from app.services.notifications.slack import send_slack


def enqueue_alert(db, monitor, event_key, message):
    existing = set(db.scalars(select(Notification.channel).where(
        Notification.monitor_id == monitor.id, Notification.event_key == event_key,
    )))
    for channel, destination in (("slack", monitor.slack_webhook), ("email", monitor.alert_email)):
        if destination and channel not in existing:
            db.add(Notification(
                monitor_id=monitor.id, event_key=event_key, channel=channel,
                destination=destination, message=message,
            ))


def retry_or_fail(notification, delay=0):
    if notification.attempts >= 6 or now() - notification.created_at >= timedelta(hours=20):
        notification.state = "failed"
        return
    seconds = max(delay, 15 * 2 ** (notification.attempts - 1))
    notification.state = "pending"
    notification.next_attempt_at = now() + timedelta(seconds=min(seconds, 3600))


def record_response(notification, response):
    if response.is_success:
        notification.state = "sent"
        notification.delivered_at = now()
        notification.last_error = None
        return

    notification.last_error = f"Provider returned HTTP {response.status_code}"
    if response.status_code == 429:
        delay = response.headers.get("retry-after", "")
        retry_or_fail(notification, int(delay) if delay.isdecimal() and len(delay) <= 8 else 0)
    elif notification.channel == "email" and (response.status_code >= 500 or response.status_code == 409):
        retry_or_fail(notification)
    elif notification.channel == "slack" and response.status_code >= 500:
        notification.state = "uncertain"
    else:
        notification.state = "failed"


def deliver(notification_id):
    with SessionLocal.begin() as db:
        notification = db.scalar(select(Notification).where(Notification.id == notification_id).with_for_update())
        if notification is None or notification.state != "pending" or notification.next_attempt_at > now():
            return
        notification.attempts += 1
        if notification.channel == "email":
            if not settings.resend_api_key or not settings.resend_from_email:
                notification.state = "failed"
                notification.last_error = "Resend sender or API key is missing"
                return
            if now() - notification.created_at >= timedelta(hours=20):
                notification.state = "failed"
                notification.last_error = "Delivery retry window expired"
                return
            try:
                response = send_email(notification.destination, notification.message, notification.id)
            except httpx.RequestError:
                notification.last_error = "Could not confirm provider response"
                retry_or_fail(notification)
            else:
                record_response(notification, response)
            return

        # Commit the Slack claim before calling a provider without an idempotency key.
        notification.state = "uncertain"
        notification.last_error = "Could not confirm provider response"
        destination, message = notification.destination, notification.message

    try:
        response = send_slack(destination, message)
    except (httpx.RequestError, ValueError):
        return
    with SessionLocal.begin() as db:
        notification = db.get(Notification, notification_id)
        if notification is not None:
            record_response(notification, response)
