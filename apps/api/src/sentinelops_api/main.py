from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from sentinelops_api.config import get_settings
from sentinelops_api.monitoring.client import create_http_client
from sentinelops_api.routers import incident_router, service_router
from sentinelops_api.schemas import HealthResponse

API_VERSION = "0.1.0"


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

    return application


app = create_app()
