import os
from time import monotonic, sleep

import pytest
from celery.contrib.testing.worker import start_worker

from app.services.checks import CheckResult
from app.workers import tasks
from app.workers.celery_app import celery
from test_monitoring import create_monitor, register


def test_dispatch_reaches_worker_through_broker(client, monkeypatch):
    broker = os.environ.get("TEST_BROKER_URL")
    if not broker:
        pytest.skip("Set TEST_BROKER_URL to exercise a Celery broker")
    monkeypatch.setitem(celery.conf, "broker_url", broker)
    queue = "pulse-integration-test"
    monkeypatch.setitem(celery.conf, "task_default_queue", queue)

    async def measure(_monitor):
        return CheckResult(True, 200, 145), False, None

    monkeypatch.setattr(tasks, "measure", measure)
    register(client)
    monitor_id = create_monitor(client)
    with start_worker(celery, pool="solo", queues=[queue], perform_ping_check=False):
        tasks.dispatch.apply_async(queue=queue)
        deadline = monotonic() + 12
        while monotonic() < deadline:
            detail = client.get(f"/api/monitors/{monitor_id}").json()
            if detail["checks"]:
                assert detail["monitor"]["status"] == "healthy"
                assert detail["checks"][0]["latency_ms"] == 145
                return
            sleep(0.25)
    pytest.fail("The worker did not complete the queued check")
