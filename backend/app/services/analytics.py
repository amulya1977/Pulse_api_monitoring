from datetime import UTC, datetime, time, timedelta
from math import ceil

from sqlalchemy import select

from app.db.models import Check, now


def percentage(passed, total):
    return round(passed * 100 / total, 2) if total else None


def summarize(db, monitor_id, current_time=None):
    end = current_time or now()
    start = end - timedelta(days=30)
    first_day = end.date() - timedelta(days=29)
    days = {first_day + timedelta(days=offset): [0, 0] for offset in range(30)}
    passed = total = 0
    latencies = []
    day_start = datetime.combine(first_day, time.min, tzinfo=UTC)
    statement = select(Check.checked_at, Check.success, Check.latency_ms).where(
        Check.monitor_id == monitor_id, Check.checked_at >= min(start, day_start),
        Check.checked_at <= end, Check.success.is_not(None),
    )
    for timestamp, success, latency in db.execute(statement):
        day = days.get(timestamp.date())
        if day is not None:
            day[0] += int(success)
            day[1] += 1
        if timestamp >= start:
            passed += int(success)
            total += 1
            if success and latency is not None:
                latencies.append(latency)

    latencies.sort()

    def percentile(fraction):
        return latencies[ceil(len(latencies) * fraction) - 1] if latencies else None

    return {
        "uptime": percentage(passed, total),
        "total_checks": total,
        "p50_ms": percentile(0.50),
        "p95_ms": percentile(0.95),
        "p99_ms": percentile(0.99),
        "days": [
            {"date": date.isoformat(), "uptime": percentage(good, count), "checks": count}
            for date, (good, count) in days.items()
        ],
    }
