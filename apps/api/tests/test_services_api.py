import asyncio
import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from sentinelops_api.database import Base, get_session
from sentinelops_api.dependencies import get_http_checker
from sentinelops_api.exceptions import UnsafeTargetError
from sentinelops_api.main import create_app
from sentinelops_api.monitoring.http_checker import HealthCheckOutcome
from sentinelops_api.schemas import CheckStatus


@pytest.fixture
def client(tmp_path) -> Iterator[TestClient]:
    database_path = tmp_path / "sentinelops-test.db"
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


def create_service(
    client: TestClient,
    *,
    name: str = "Example API",
    url: str = "https://example.com",
    check_interval_seconds: int = 30,
) -> dict:
    response = client.post(
        "/services",
        json={
            "name": name,
            "url": url,
            "check_interval_seconds": check_interval_seconds,
        },
    )
    assert response.status_code == 201
    return response.json()


def test_list_services_is_empty_initially(client: TestClient) -> None:
    response = client.get("/services")

    assert response.status_code == 200
    assert response.json() == []


def test_create_and_list_service(client: TestClient) -> None:
    created_service = create_service(client)
    assert uuid.UUID(created_service["id"])
    assert created_service["name"] == "Example API"
    assert created_service["url"] == "https://example.com/"
    assert created_service["check_interval_seconds"] == 30
    assert created_service["is_active"] is True

    list_response = client.get("/services")

    assert list_response.status_code == 200
    assert list_response.json() == [created_service]


def test_create_service_rejects_invalid_input(client: TestClient) -> None:
    response = client.post(
        "/services",
        json={
            "name": "Invalid API",
            "url": "not-a-url",
            "check_interval_seconds": 9,
        },
    )

    assert response.status_code == 422


def test_create_service_rejects_duplicate_name(client: TestClient) -> None:
    payload = {
        "name": "Duplicate API",
        "url": "https://example.com",
    }

    first_response = client.post("/services", json=payload)
    duplicate_response = client.post("/services", json=payload)

    assert first_response.status_code == 201
    assert duplicate_response.status_code == 409
    assert duplicate_response.json() == {
        "detail": "A service named 'Duplicate API' already exists."
    }


def test_get_service_by_id(client: TestClient) -> None:
    created_service = create_service(client)

    response = client.get(f"/services/{created_service['id']}")

    assert response.status_code == 200
    assert response.json() == created_service


def test_get_service_returns_not_found(client: TestClient) -> None:
    response = client.get(f"/services/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Service not found."}


def test_patch_service_updates_only_provided_fields(client: TestClient) -> None:
    created_service = create_service(client)

    response = client.patch(
        f"/services/{created_service['id']}",
        json={
            "url": "https://api.example.com/v1",
            "check_interval_seconds": 45,
            "is_active": False,
        },
    )

    assert response.status_code == 200
    updated_service = response.json()
    assert updated_service["name"] == created_service["name"]
    assert updated_service["url"] == "https://api.example.com/v1"
    assert updated_service["check_interval_seconds"] == 45
    assert updated_service["is_active"] is False


@pytest.mark.parametrize("payload", [{}, {"name": None}, {"unknown": "value"}])
def test_patch_service_rejects_empty_or_null_updates(
    client: TestClient,
    payload: dict,
) -> None:
    created_service = create_service(client)

    response = client.patch(f"/services/{created_service['id']}", json=payload)

    assert response.status_code == 422


def test_patch_service_rejects_duplicate_name(client: TestClient) -> None:
    create_service(client, name="Existing API")
    service_to_update = create_service(client, name="Another API")

    response = client.patch(
        f"/services/{service_to_update['id']}",
        json={"name": "Existing API"},
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "A service named 'Existing API' already exists."
    }


def test_delete_service(client: TestClient) -> None:
    created_service = create_service(client)

    delete_response = client.delete(f"/services/{created_service['id']}")
    get_response = client.get(f"/services/{created_service['id']}")
    list_response = client.get("/services")

    assert delete_response.status_code == 204
    assert delete_response.content == b""
    assert get_response.status_code == 404
    assert list_response.json() == []


def test_delete_service_returns_not_found(client: TestClient) -> None:
    response = client.delete(f"/services/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Service not found."}


def test_run_manual_check_persists_and_returns_result(
    client: TestClient,
) -> None:
    created_service = create_service(client)

    class SuccessfulChecker:
        async def check(self, url: str) -> HealthCheckOutcome:
            assert url == "https://example.com/"
            return HealthCheckOutcome(
                status=CheckStatus.SUCCESS,
                status_code=200,
                response_time_ms=42,
                error_message=None,
            )

    client.app.dependency_overrides[get_http_checker] = SuccessfulChecker

    response = client.post(f"/services/{created_service['id']}/checks")

    assert response.status_code == 201
    result = response.json()
    assert uuid.UUID(result["id"])
    assert result["service_id"] == created_service["id"]
    assert result["status"] == "success"
    assert result["status_code"] == 200
    assert result["response_time_ms"] == 42
    assert result["error_message"] is None
    assert result["checked_at"]


def test_run_manual_check_stores_network_failure(client: TestClient) -> None:
    created_service = create_service(client)

    class FailingChecker:
        async def check(self, _url: str) -> HealthCheckOutcome:
            return HealthCheckOutcome(
                status=CheckStatus.FAILURE,
                status_code=None,
                response_time_ms=5_000,
                error_message="Request timed out.",
            )

    client.app.dependency_overrides[get_http_checker] = FailingChecker

    response = client.post(f"/services/{created_service['id']}/checks")

    assert response.status_code == 201
    assert response.json()["status"] == "failure"
    assert response.json()["error_message"] == "Request timed out."


def test_run_manual_check_rejects_unsafe_target(client: TestClient) -> None:
    created_service = create_service(client, url="http://localhost")

    class UnsafeChecker:
        async def check(self, _url: str) -> HealthCheckOutcome:
            raise UnsafeTargetError

    client.app.dependency_overrides[get_http_checker] = UnsafeChecker

    response = client.post(f"/services/{created_service['id']}/checks")

    assert response.status_code == 422
    assert response.json() == {
        "detail": "Service target must resolve only to public IP addresses."
    }


def test_run_manual_check_returns_not_found(client: TestClient) -> None:
    response = client.post(f"/services/{uuid.uuid4()}/checks")

    assert response.status_code == 404
    assert response.json() == {"detail": "Service not found."}


def test_create_service_rejects_url_credentials(client: TestClient) -> None:
    response = client.post(
        "/services",
        json={
            "name": "Credential URL",
            "url": "https://user:password@example.com",
        },
    )

    assert response.status_code == 422
