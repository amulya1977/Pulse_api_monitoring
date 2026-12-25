import logging
from os import getpid

from celery import Celery
from celery.signals import worker_process_init

from app.config import settings
from app.db.session import engine


# HTTPX info logs can include monitor URL query parameters and webhook paths.
logging.getLogger("httpx").setLevel(logging.WARNING)

parent_process_id = getpid()
celery = Celery("pulse", broker=settings.redis_url, include=["app.workers.tasks"])
celery.conf.update(
    enable_utc=True,
    task_ignore_result=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "dispatch-monitor-checks": {"task": "pulse.dispatch", "schedule": 5.0},
        "dispatch-notifications": {"task": "pulse.dispatch_notifications", "schedule": 5.0},
    },
)


@worker_process_init.connect
def reset_inherited_database_pool(**_kwargs):
    if getpid() != parent_process_id:
        engine.dispose(close=False)
