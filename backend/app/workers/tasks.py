import asyncio
from datetime import timedelta

from sqlalchemy import and_, delete, or_, select
from sqlalchemy.exc import OperationalError

from app.db.models import Check, Monitor, Notification, now
from app.db.session import SessionLocal
from app.services.certificates import certificate_due, certificate_expiry
from app.services.checks import check_http
from app.services.incidents import apply_certificate, apply_result
from app.services.notifications.delivery import deliver
from app.workers.celery_app import celery


@celery.task(name="pulse.dispatch", expires=10)
def dispatch():
    with SessionLocal.begin() as db:
        current_time = now()
        pending = and_(Check.monitor_id == Monitor.id, Check.checked_at.is_(None))
        due = db.execute(
            select(Monitor, Check.id).outerjoin(Check, pending)
            .where(
                Monitor.next_check_at <= current_time,
                or_(Monitor.enabled.is_(True), Check.id.is_not(None)),
            )
            .order_by(Monitor.next_check_at)
            .limit(200).with_for_update(of=Monitor, skip_locked=True)
        )
        jobs = []
        for monitor, check_id in due:
            if check_id is None:
                check = Check(monitor_id=monitor.id, revision=monitor.revision, scheduled_at=current_time)
                db.add(check)
                db.flush()
                check_id = check.id
            # A pending row survives broker outages and is published again after this lease.
            monitor.next_check_at = current_time + timedelta(seconds=15)
            jobs.append(check_id)

    for check_id in jobs:
        run_check.delay(check_id)


async def measure(monitor):
    result = await check_http(monitor.url, monitor.expected_status, monitor.timeout_ms)
    inspect_certificate = certificate_due(monitor, now())
    expiry = await certificate_expiry(monitor.url) if inspect_certificate else None
    return result, inspect_certificate, expiry


@celery.task(name="pulse.check", autoretry_for=(OperationalError,), retry_backoff=True, max_retries=4)
def run_check(check_id):
    with SessionLocal.begin() as db:
        check = db.scalar(select(Check).where(Check.id == check_id).with_for_update(of=Check, skip_locked=True))
        if check is None or check.checked_at is not None:
            return
        monitor = db.get(Monitor, check.monitor_id)
        if not monitor.enabled or monitor.revision != check.revision:
            db.execute(delete(Check).where(Check.id == check.id))
            return

        result, inspect_certificate, expiry = asyncio.run(measure(monitor))
        monitor = db.scalar(
            select(Monitor).where(Monitor.id == check.monitor_id)
            .with_for_update().execution_options(populate_existing=True)
        )
        if not monitor.enabled or monitor.revision != check.revision:
            db.delete(check)
            return

        check.checked_at = now()
        check.success = result.success
        check.status_code = result.status_code
        check.latency_ms = result.latency_ms
        check.error = result.error
        monitor.next_check_at = max(
            check.scheduled_at + timedelta(seconds=monitor.interval_seconds), check.checked_at,
        )
        apply_result(db, monitor, check)
        if inspect_certificate:
            apply_certificate(db, monitor, check.checked_at, expiry)


@celery.task(name="pulse.dispatch_notifications", expires=10)
def dispatch_notifications():
    with SessionLocal() as db:
        notification_ids = list(db.scalars(select(Notification.id).where(
            Notification.state == "pending", Notification.next_attempt_at <= now(),
        ).order_by(Notification.next_attempt_at).limit(200)))
    for notification_id in notification_ids:
        send_notification.delay(notification_id)


@celery.task(name="pulse.notify", autoretry_for=(OperationalError,), retry_backoff=True, max_retries=4)
def send_notification(notification_id):
    deliver(notification_id)
