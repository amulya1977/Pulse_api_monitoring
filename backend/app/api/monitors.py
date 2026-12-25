from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.auth import CurrentUser, DB
from app.config import settings
from app.db.models import Check, Incident, Monitor, Notification, now
from app.schemas.monitor import CheckView, IncidentView, MonitorInput, MonitorView, NotificationView
from app.services.analytics import summarize
from app.services.incidents import reset_monitor


router = APIRouter(prefix="/monitors", tags=["monitors"])


def owned_monitor(db, owner, monitor_id, lock=False):
    statement = select(Monitor).where(
        Monitor.id == monitor_id, Monitor.owner_id == owner.id, Monitor.deleted_at.is_(None),
    )
    monitor = db.scalar(statement.with_for_update() if lock else statement)
    if monitor is None:
        raise HTTPException(404, "Monitor not found")
    return monitor


def view(monitor):
    return MonitorView.model_validate(monitor).model_copy(
        update={"slack_configured": bool(monitor.slack_webhook)}
    )


def values(data: MonitorInput):
    result = data.model_dump(mode="json")
    if result["alert_email"] and not (settings.resend_api_key and settings.resend_from_email):
        raise HTTPException(422, "Configure the Resend API key and sender before enabling email alerts")
    return result


@router.get("", response_model=list[MonitorView])
def list_monitors(db: DB, user: CurrentUser):
    return [view(monitor) for monitor in db.scalars(select(Monitor).where(
        Monitor.owner_id == user.id, Monitor.deleted_at.is_(None),
    ).order_by(Monitor.created_at, Monitor.id))]


@router.post("", response_model=MonitorView, status_code=201)
def create_monitor(data: MonitorInput, db: DB, user: CurrentUser):
    monitor = Monitor(owner_id=user.id, **values(data))
    db.add(monitor)
    db.commit()
    return view(monitor)


@router.get("/{monitor_id}")
def detail(monitor_id: str, db: DB, user: CurrentUser):
    monitor = owned_monitor(db, user, monitor_id)
    checks = db.scalars(select(Check).where(
        Check.monitor_id == monitor.id, Check.success.is_not(None),
    ).order_by(Check.checked_at.desc()).limit(120))
    incidents = db.scalars(select(Incident).where(
        Incident.monitor_id == monitor.id,
    ).order_by(Incident.started_at.desc()).limit(30))
    notifications = db.scalars(select(Notification).where(
        Notification.monitor_id == monitor.id,
    ).order_by(Notification.created_at.desc()).limit(30))
    return {
        "monitor": view(monitor), "summary": summarize(db, monitor.id),
        "checks": [CheckView.model_validate(check) for check in checks],
        "incidents": [IncidentView.model_validate(incident) for incident in incidents],
        "notifications": [NotificationView.model_validate(item) for item in notifications],
    }


@router.put("/{monitor_id}", response_model=MonitorView)
def update_monitor(monitor_id: str, data: MonitorInput, db: DB, user: CurrentUser):
    monitor = owned_monitor(db, user, monitor_id, lock=True)
    updates = values(data)
    if "slack_webhook" not in data.model_fields_set:
        updates.pop("slack_webhook")
    endpoint_changed = monitor.url != updates["url"]
    condition_changed = any(
        getattr(monitor, field) != updates[field]
        for field in ("url", "expected_status", "failure_threshold", "timeout_ms", "enabled")
    )
    if condition_changed:
        reset_monitor(db, monitor, "paused" if not data.enabled else "settings_changed")
    if endpoint_changed or monitor.certificate_warning_days != data.certificate_warning_days:
        monitor.certificate_checked_at = None
        monitor.certificate_expires_at = None
    if monitor.interval_seconds != data.interval_seconds:
        monitor.next_check_at = now()
    for key, value in updates.items():
        setattr(monitor, key, value)
    db.commit()
    return view(monitor)


@router.delete("/{monitor_id}", status_code=204)
def delete_monitor(monitor_id: str, db: DB, user: CurrentUser):
    monitor = owned_monitor(db, user, monitor_id, lock=True)
    reset_monitor(db, monitor, "removed")
    monitor.enabled = monitor.public = False
    monitor.deleted_at = now()
    db.commit()
