import asyncio
import ipaddress
import socket
from dataclasses import dataclass
from time import perf_counter

import httpx

from app.config import settings


class UnsafeTarget(ValueError):
    pass


@dataclass(frozen=True)
class Target:
    url: httpx.URL
    address: str
    hostname: str
    port: int


@dataclass(frozen=True)
class CheckResult:
    success: bool
    status_code: int | None
    latency_ms: int
    error: str | None = None


async def resolve_target(url: str) -> Target:
    original = httpx.URL(url)
    port = original.port or (443 if original.scheme == "https" else 80)
    hostname = original.raw_host.decode("ascii")
    if settings.demo_enabled and url == settings.demo_url:
        return Target(original, hostname, hostname, port)

    addresses = await asyncio.get_running_loop().getaddrinfo(
        hostname, port, type=socket.SOCK_STREAM
    )
    ips = [ipaddress.ip_address(address[4][0]) for address in addresses]
    if not ips or any(
        not ip.is_global or ip.is_multicast or ip.is_reserved or getattr(ip, "ipv4_mapped", None)
        for ip in ips
    ):
        raise UnsafeTarget("Endpoint must resolve to a public Internet address")
    address = str(next((ip for ip in ips if ip.version == 4), ips[0]))
    return Target(original.copy_with(host=address), address, hostname, port)


async def check_http(url: str, expected_status: int, timeout_ms: int) -> CheckResult:
    started = perf_counter()

    def elapsed():
        return round((perf_counter() - started) * 1000)

    try:
        async with asyncio.timeout(timeout_ms / 1000):
            target = await resolve_target(url)
            host_header = httpx.Request("GET", url).headers["host"]
            async with httpx.AsyncClient(trust_env=False, follow_redirects=False, timeout=None) as client:
                async with client.stream(
                    "GET", target.url, headers={"Host": host_header},
                    extensions={"sni_hostname": target.hostname},
                ) as response:
                    status = response.status_code
                    if status == expected_status:
                        return CheckResult(True, status, elapsed())
                    return CheckResult(False, status, elapsed(), f"Expected HTTP {expected_status}, received {status}")
    except TimeoutError:
        return CheckResult(False, None, elapsed(), f"Timed out after {timeout_ms} ms")
    except UnsafeTarget as error:
        return CheckResult(False, None, elapsed(), str(error))
    except socket.gaierror:
        return CheckResult(False, None, elapsed(), "DNS lookup failed")
    except (httpx.RequestError, OSError):
        return CheckResult(False, None, elapsed(), "Connection or TLS verification failed")
