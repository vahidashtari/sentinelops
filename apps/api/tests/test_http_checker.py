import asyncio
import ipaddress

import httpx
import pytest

from sentinelops_api.exceptions import UnsafeTargetError
from sentinelops_api.monitoring.http_checker import HttpChecker
from sentinelops_api.schemas import CheckStatus

PUBLIC_ADDRESS = ipaddress.ip_address("93.184.216.34")
PRIVATE_ADDRESS = ipaddress.ip_address("127.0.0.1")


async def resolve_to_public_address(
    _host: str,
    _port: int,
) -> set[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    return {PUBLIC_ADDRESS}


def test_http_checker_records_success() -> None:
    async def scenario():
        transport = httpx.MockTransport(
            lambda request: httpx.Response(204, request=request)
        )
        async with httpx.AsyncClient(transport=transport) as client:
            checker = HttpChecker(client, resolver=resolve_to_public_address)
            return await checker.check("https://example.com/health")

    outcome = asyncio.run(scenario())

    assert outcome.status is CheckStatus.SUCCESS
    assert outcome.status_code == 204
    assert outcome.response_time_ms >= 0
    assert outcome.error_message is None


def test_http_checker_records_http_failure() -> None:
    async def scenario():
        transport = httpx.MockTransport(
            lambda request: httpx.Response(503, request=request)
        )
        async with httpx.AsyncClient(transport=transport) as client:
            checker = HttpChecker(client, resolver=resolve_to_public_address)
            return await checker.check("https://example.com/health")

    outcome = asyncio.run(scenario())

    assert outcome.status is CheckStatus.FAILURE
    assert outcome.status_code == 503
    assert outcome.error_message == "Unexpected HTTP status 503."


def test_http_checker_records_timeout_without_leaking_details() -> None:
    def time_out(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("sensitive transport details", request=request)

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.MockTransport(time_out)) as client:
            checker = HttpChecker(client, resolver=resolve_to_public_address)
            return await checker.check("https://example.com/health")

    outcome = asyncio.run(scenario())

    assert outcome.status is CheckStatus.FAILURE
    assert outcome.status_code is None
    assert outcome.error_message == "Request timed out."


def test_http_checker_blocks_private_target_before_request() -> None:
    request_was_sent = False

    def record_request(request: httpx.Request) -> httpx.Response:
        nonlocal request_was_sent
        request_was_sent = True
        return httpx.Response(200, request=request)

    async def resolve_to_private_address(
        _host: str,
        _port: int,
    ) -> set[ipaddress.IPv4Address | ipaddress.IPv6Address]:
        return {PRIVATE_ADDRESS}

    async def scenario() -> None:
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(record_request)
        ) as client:
            checker = HttpChecker(client, resolver=resolve_to_private_address)
            await checker.check("http://localhost/internal")

    with pytest.raises(UnsafeTargetError):
        asyncio.run(scenario())

    assert request_was_sent is False


def test_http_checker_records_dns_failure() -> None:
    async def fail_to_resolve(
        _host: str,
        _port: int,
    ) -> set[ipaddress.IPv4Address | ipaddress.IPv6Address]:
        raise OSError("sensitive resolver details")

    async def scenario():
        async with httpx.AsyncClient() as client:
            checker = HttpChecker(client, resolver=fail_to_resolve)
            return await checker.check("https://missing.example")

    outcome = asyncio.run(scenario())

    assert outcome.status is CheckStatus.FAILURE
    assert outcome.status_code is None
    assert outcome.error_message == "DNS resolution failed."
