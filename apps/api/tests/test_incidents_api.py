import asyncio
import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from sentinelops_api.database import Base, get_session
from sentinelops_api.dependencies import get_http_checker
from sentinelops_api.main import create_app
from sentinelops_api.monitoring.http_checker import HealthCheckOutcome
from sentinelops_api.schemas import CheckStatus


@pytest.fixture
def client(tmp_path) -> Iterator[TestClient]:
    database_path = tmp_path / "sentinelops-incidents-test.db"
    test_engine = create_async_engine(f"sqlite+aiosqlite:///{database_path}")
    session_factory = async_sessionmaker(test_engine, expire_on_commit=False)

    async def create_schema() -> None:
        async with test_engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def override_session():
        async with session_factory() as session:
            yield session

    asyncio.run(create_schema())

    application = create_app()
    application.dependency_overrides[get_session] = override_session

    with TestClient(application) as test_client:
        yield test_client

    application.dependency_overrides.clear()
    asyncio.run(test_engine.dispose())


class SequenceChecker:
    def __init__(self, outcomes: list[HealthCheckOutcome]) -> None:
        self.outcomes = iter(outcomes)

    async def check(self, _url: str) -> HealthCheckOutcome:
        return next(self.outcomes)


def failure(status_code: int = 503) -> HealthCheckOutcome:
    return HealthCheckOutcome(
        status=CheckStatus.FAILURE,
        status_code=status_code,
        response_time_ms=50,
        error_message=f"Unexpected HTTP status {status_code}.",
    )


def success() -> HealthCheckOutcome:
    return HealthCheckOutcome(
        status=CheckStatus.SUCCESS,
        status_code=200,
        response_time_ms=20,
        error_message=None,
    )


def create_service(client: TestClient) -> dict:
    response = client.post(
        "/services",
        json={
            "name": "Incident API",
            "url": "https://example.com",
            "check_interval_seconds": 30,
        },
    )
    assert response.status_code == 201
    return response.json()


def run_check(client: TestClient, service_id: str) -> None:
    response = client.post(f"/services/{service_id}/checks")
    assert response.status_code == 201


def test_three_failures_open_one_incident(client: TestClient) -> None:
    service = create_service(client)
    checker = SequenceChecker([failure(), failure(), failure(), failure()])
    client.app.dependency_overrides[get_http_checker] = lambda: checker

    run_check(client, service["id"])
    run_check(client, service["id"])
    assert client.get("/incidents").json() == []

    run_check(client, service["id"])
    open_incidents = client.get("/incidents?status=open").json()

    assert len(open_incidents) == 1
    incident = open_incidents[0]
    assert uuid.UUID(incident["id"])
    assert incident["service_id"] == service["id"]
    assert incident["status"] == "open"
    assert incident["started_at"]
    assert incident["resolved_at"] is None

    run_check(client, service["id"])
    assert client.get("/incidents?status=open").json() == [incident]


def test_two_successes_resolve_existing_incident(client: TestClient) -> None:
    service = create_service(client)
    checker = SequenceChecker([failure(), failure(), failure(), success(), success()])
    client.app.dependency_overrides[get_http_checker] = lambda: checker

    for _ in range(4):
        run_check(client, service["id"])

    open_incidents = client.get("/incidents?status=open").json()
    assert len(open_incidents) == 1

    run_check(client, service["id"])

    assert client.get("/incidents?status=open").json() == []
    resolved_incidents = client.get("/incidents?status=resolved").json()
    assert len(resolved_incidents) == 1
    assert resolved_incidents[0]["id"] == open_incidents[0]["id"]
    assert resolved_incidents[0]["status"] == "resolved"
    assert resolved_incidents[0]["resolved_at"] is not None


def test_incidents_can_be_filtered_by_service(client: TestClient) -> None:
    service = create_service(client)

    response = client.get(f"/incidents?service_id={service['id']}")

    assert response.status_code == 200
    assert response.json() == []


def test_incidents_reject_invalid_status(client: TestClient) -> None:
    response = client.get("/incidents?status=unknown")

    assert response.status_code == 422
