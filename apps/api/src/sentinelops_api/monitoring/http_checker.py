import asyncio
import ipaddress
import socket
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

import httpx

from sentinelops_api.exceptions import UnsafeTargetError
from sentinelops_api.schemas import CheckStatus

IPAddress = ipaddress.IPv4Address | ipaddress.IPv6Address
Resolver = Callable[[str, int], Awaitable[set[IPAddress]]]


@dataclass(frozen=True, slots=True)
class HealthCheckOutcome:
    """Transport-independent result returned by the HTTP checker."""

    status: CheckStatus
    status_code: int | None
    response_time_ms: int
    error_message: str | None


class HttpChecker:
    """Safely execute one HTTP availability check."""

    def __init__(
        self,
        client: httpx.AsyncClient,
        *,
        resolver: Resolver | None = None,
    ) -> None:
        self.client = client
        self.resolver = resolver or resolve_host

    async def check(self, url: str) -> HealthCheckOutcome:
        started_at = time.perf_counter_ns()

        try:
            await self._validate_public_target(url)
        except UnsafeTargetError:
            raise
        except OSError:
            return self._failure(started_at, "DNS resolution failed.")

        try:
            async with self.client.stream("GET", url) as response:
                status_code = response.status_code
        except httpx.TimeoutException:
            return self._failure(started_at, "Request timed out.")
        except httpx.RequestError:
            return self._failure(started_at, "Network request failed.")

        response_time_ms = _elapsed_milliseconds(started_at)
        if 200 <= status_code < 400:
            return HealthCheckOutcome(
                status=CheckStatus.SUCCESS,
                status_code=status_code,
                response_time_ms=response_time_ms,
                error_message=None,
            )

        return HealthCheckOutcome(
            status=CheckStatus.FAILURE,
            status_code=status_code,
            response_time_ms=response_time_ms,
            error_message=f"Unexpected HTTP status {status_code}.",
        )

    async def _validate_public_target(self, url: str) -> None:
        target = httpx.URL(url)
        if target.username or target.password or target.host is None:
            raise UnsafeTargetError

        addresses = await self.resolver(target.host, target.port)
        if not addresses or any(not address.is_global for address in addresses):
            raise UnsafeTargetError

    @staticmethod
    def _failure(started_at: int, message: str) -> HealthCheckOutcome:
        return HealthCheckOutcome(
            status=CheckStatus.FAILURE,
            status_code=None,
            response_time_ms=_elapsed_milliseconds(started_at),
            error_message=message,
        )


async def resolve_host(host: str, port: int) -> set[IPAddress]:
    """Resolve every address for a target without blocking the event loop."""

    address_info = await asyncio.to_thread(
        socket.getaddrinfo,
        host,
        port,
        type=socket.SOCK_STREAM,
    )
    return {ipaddress.ip_address(item[4][0]) for item in address_info}


def _elapsed_milliseconds(started_at: int) -> int:
    return max(0, round((time.perf_counter_ns() - started_at) / 1_000_000))
