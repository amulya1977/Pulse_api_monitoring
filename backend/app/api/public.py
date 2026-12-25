from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.auth import DB
from app.db.models import Incident, Monitor, User
from app.services.analytics import summarize


router = APIRouter(prefix="/status", tags=["public status"])


@router.get("/{slug}")
def status_page(slug: str, db: DB):
    if db.get(User, slug) is None:
        raise HTTPException(404, "Status page not found")
    monitors = list(db.scalars(select(Monitor).where(
        Monitor.owner_id == slug, Monitor.public.is_(True), Monitor.deleted_at.is_(None),
    ).order_by(Monitor.created_at, Monitor.id)))
    components = []
    for monitor in monitors:
        summary = summarize(db, monitor.id)
        incidents = db.scalars(select(Incident).where(
            Incident.monitor_id == monitor.id,
            (Incident.resolved_at.is_(None)) | (Incident.resolution == "recovered"),
        ).order_by(Incident.started_at.desc()).limit(10))
        components.append({
            "id": monitor.id, "name": monitor.name,
            "status": monitor.status if monitor.enabled else "paused",
            "uptime": summary["uptime"], "days": summary["days"],
            "incidents": [
                {"id": incident.id, "started_at": incident.started_at, "resolved_at": incident.resolved_at}
                for incident in incidents
            ],
        })
    return {"components": components}
