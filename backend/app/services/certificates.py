import asyncio
import ssl
from datetime import UTC, datetime, timedelta

from app.services.checks import UnsafeTarget, resolve_target


async def certificate_expiry(url: str) -> datetime | None:
    try:
        async with asyncio.timeout(5):
            target = await resolve_target(url)
            _, writer = await asyncio.open_connection(
                target.address, target.port, ssl=ssl.create_default_context(),
                server_hostname=target.hostname,
            )
            try:
                certificate = writer.get_extra_info("ssl_object").getpeercert()
                return datetime.fromtimestamp(ssl.cert_time_to_seconds(certificate["notAfter"]), UTC)
            finally:
                writer.close()
    except (TimeoutError, OSError, UnsafeTarget):
        return None


def certificate_due(monitor, current_time):
    return monitor.url.startswith("https://") and (
        monitor.certificate_checked_at is None
        or monitor.certificate_checked_at <= current_time - timedelta(hours=12)
    )
