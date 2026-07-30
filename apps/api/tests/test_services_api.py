import asyncio
import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from sentinelops_api.database import Base, get_session
from sentinelops_api.main import create_app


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


def test_list_services_is_empty_initially(client: TestClient) -> None:
    response = client.get("/services")

    assert response.status_code == 200
    assert response.json() == []


def test_create_and_list_service(client: TestClient) -> None:
    create_response = client.post(
        "/services",
        json={
            "name": "Example API",
            "url": "https://example.com",
            "check_interval_seconds": 30,
        },
    )

    assert create_response.status_code == 201
    created_service = create_response.json()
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
