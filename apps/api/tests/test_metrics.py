from fastapi.testclient import TestClient
from prometheus_client.parser import text_string_to_metric_families

from sentinelops_api.main import API_VERSION, create_app


def metric_samples(payload: str, family_name: str):
    families = text_string_to_metric_families(payload)
    family = next(family for family in families if family.name == family_name)
    return list(family.samples)


def test_metrics_exposes_api_and_runtime_information() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/metrics")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert f'sentinelops_api_info{{version="{API_VERSION}"}} 1.0' in response.text
    assert "python_info" in response.text


def test_metrics_records_route_template_status_and_duration() -> None:
    with TestClient(create_app()) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/openapi.json").status_code == 200
        assert client.get("/not-found").status_code == 404
        assert client.get("/services/not-a-uuid").status_code == 422
        response = client.get("/metrics")

    request_samples = metric_samples(response.text, "sentinelops_http_requests")
    request_labels = {
        (sample.labels["method"], sample.labels["route"], sample.labels["status_code"])
        for sample in request_samples
        if sample.name == "sentinelops_http_requests_total"
    }
    assert ("GET", "/openapi.json", "200") in request_labels
    assert ("GET", "unmatched", "404") in request_labels
    assert ("GET", "/services/{service_id}", "422") in request_labels
    assert not any("not-a-uuid" in labels[1] for labels in request_labels)
    assert not any(labels[1] == "/health" for labels in request_labels)
    assert not any(labels[1] == "/metrics" for labels in request_labels)

    duration_samples = metric_samples(
        response.text, "sentinelops_http_request_duration_seconds"
    )
    openapi_count = next(
        sample
        for sample in duration_samples
        if sample.name == "sentinelops_http_request_duration_seconds_count"
        and sample.labels == {"method": "GET", "route": "/openapi.json"}
    )
    assert openapi_count.value == 1


def test_metrics_in_progress_returns_to_zero() -> None:
    with TestClient(create_app()) as client:
        client.get("/openapi.json")
        response = client.get("/metrics")

    in_progress = metric_samples(response.text, "sentinelops_http_requests_in_progress")
    get_requests = next(
        sample
        for sample in in_progress
        if sample.name == "sentinelops_http_requests_in_progress"
        and sample.labels == {"method": "GET"}
    )
    assert get_requests.value == 0
