from datetime import timedelta

from sqlalchemy import select

from app.db.models import Incident, now
from app.services.notifications.delivery import enqueue_alert


def open_incident(db, monitor_id):
    return db.scalar(select(Incident).where(
        Incident.monitor_id == monitor_id, Incident.resolved_at.is_(None),
    ))


def reset_monitor(db, monitor, reason):
    incident = open_incident(db, monitor.id)
    if incident:
        incident.resolved_at = now()
        incident.resolution = reason
    monitor.revision += 1
    monitor.status = "pending"
    monitor.failure_streak = 0
    monitor.first_failure_at = None
    monitor.last_checked_at = None
    monitor.next_check_at = now()


def apply_result(db, monitor, check):
    monitor.last_checked_at = check.checked_at
    if check.success:
        monitor.status = "healthy"
        monitor.failure_streak = 0
        monitor.first_failure_at = None
        incident = open_incident(db, monitor.id)
        if incident:
            incident.resolved_at = check.checked_at
            incident.resolution = "recovered"
            duration = round((incident.resolved_at - incident.started_at).total_seconds() / 60, 1)
            enqueue_alert(
                db, monitor, f"recovery:{incident.id}",
                f"{monitor.name} recovered\nChecks are passing again after {duration:g} minutes.",
            )
        return

    monitor.failure_streak += 1
    monitor.first_failure_at = monitor.first_failure_at or check.checked_at
    if monitor.failure_streak < monitor.failure_threshold:
        monitor.status = "degraded"
        return
    monitor.status = "down"
    if open_incident(db, monitor.id) is None:
        incident = Incident(
            monitor_id=monitor.id, started_at=monitor.first_failure_at,
            reason=check.error or "Check failed",
        )
        db.add(incident)
        db.flush()
        enqueue_alert(db, monitor, f"downtime:{incident.id}", f"{monitor.name} is down\n{incident.reason}")


def apply_certificate(db, monitor, checked_at, expires_at):
    monitor.certificate_checked_at = checked_at
    if expires_at is None:
        return
    monitor.certificate_expires_at = expires_at
    if expires_at <= checked_at + timedelta(days=monitor.certificate_warning_days):
        enqueue_alert(
            db, monitor, f"certificate:{int(expires_at.timestamp())}",
            f"{monitor.name} certificate expires soon\nExpires {expires_at:%Y-%m-%d %H:%M UTC}.",
        )
