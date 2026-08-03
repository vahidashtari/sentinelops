from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from sentinelops_api.config import get_settings
from sentinelops_api.monitoring.client import create_http_client
from sentinelops_api.observability import ApiMetrics, HttpMetricsMiddleware
from sentinelops_api.routers import incident_router, service_router
from sentinelops_api.schemas import HealthResponse

API_VERSION = "0.4.0"


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Own shared outbound resources for the application's lifetime."""
    settings = get_settings()
    async with create_http_client(settings) as client:
        application.state.http_client = client
        yield


def create_app() -> FastAPI:
    """Create and configure the SentinelOps API application."""
    application = FastAPI(
        title="SentinelOps API",
        description="Uptime monitoring and incident management API",
        version=API_VERSION,
        lifespan=lifespan,
    )
    metrics = ApiMetrics(version=API_VERSION)
    application.add_middleware(HttpMetricsMiddleware, metrics=metrics)
    application.include_router(incident_router)
    application.include_router(service_router)

    @application.get(
        "/health",
        response_model=HealthResponse,
        tags=["system"],
        summary="Check API readiness",
    )
    def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service="sentinelops-api",
            version=API_VERSION,
        )

    @application.get(
        "/metrics",
        include_in_schema=False,
        summary="Expose Prometheus metrics",
    )
    def prometheus_metrics():
        return metrics.response()

    return application


app = create_app()
