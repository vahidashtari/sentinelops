from fastapi.testclient import TestClient

from sentinelops_api.main import app

client = TestClient(app)


def test_health_returns_api_readiness() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "sentinelops-api",
        "version": "0.2.0",
    }


def test_health_is_documented_in_openapi_schema() -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/health" in response.json()["paths"]
