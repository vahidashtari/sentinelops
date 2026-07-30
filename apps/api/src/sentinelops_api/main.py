from fastapi import FastAPI

from sentinelops_api.routers import service_router
from sentinelops_api.schemas import HealthResponse

API_VERSION = "0.1.0"


def create_app() -> FastAPI:
    """Create and configure the SentinelOps API application."""
    application = FastAPI(
        title="SentinelOps API",
        description="Uptime monitoring and incident management API",
        version=API_VERSION,
    )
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
