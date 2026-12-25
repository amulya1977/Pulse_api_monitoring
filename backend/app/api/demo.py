import asyncio
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.api.auth import CurrentUser, DB
from app.config import settings
from app.db.models import DemoState


router = APIRouter(prefix="/demo", tags=["demo"])


class DemoInput(BaseModel):
    mode: Literal["healthy", "slow", "outage"]


def require_demo():
    if not settings.demo_enabled:
        raise HTTPException(404, "Demo is disabled")


def read_mode(db):
    require_demo()
    row = db.get(DemoState, 1)
    return row.mode if row else "healthy"


@router.get("/health")
async def health(db: DB):
    mode = await asyncio.to_thread(read_mode, db)
    db.close()
    if mode == "slow":
        await asyncio.sleep(1.2)
    return JSONResponse({"mode": mode}, status_code=503 if mode == "outage" else 200)


@router.get("/settings")
def settings_view(db: DB, _user: CurrentUser):
    return {"mode": read_mode(db), "url": settings.demo_url}


@router.put("/settings")
def set_mode(data: DemoInput, db: DB, _user: CurrentUser):
    require_demo()
    db.merge(DemoState(id=1, mode=data.mode))
    db.commit()
    return {"mode": data.mode, "url": settings.demo_url}
