from typing import Annotated

import httpx
from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops_api.database import get_session
from sentinelops_api.monitoring.http_checker import HttpChecker
from sentinelops_api.monitoring.service import MonitoringService
from sentinelops_api.repositories import (
    IncidentRepository,
    ServiceRepository,
)

DatabaseSession = Annotated[AsyncSession, Depends(get_session)]


def get_service_repository(session: DatabaseSession) -> ServiceRepository:
    """Build a repository around the request's database session."""
    return ServiceRepository(session)


ServiceRepositoryDependency = Annotated[
    ServiceRepository,
    Depends(get_service_repository),
]


def get_incident_repository(session: DatabaseSession) -> IncidentRepository:
    """Build an incident repository around the request's database session."""
    return IncidentRepository(session)


IncidentRepositoryDependency = Annotated[
    IncidentRepository,
    Depends(get_incident_repository),
]


def get_monitoring_service(session: DatabaseSession) -> MonitoringService:
    """Build the transactional monitoring use case."""
    return MonitoringService(session)


MonitoringServiceDependency = Annotated[
    MonitoringService,
    Depends(get_monitoring_service),
]


def get_http_checker(request: Request) -> HttpChecker:
    """Build a checker around the application's pooled HTTP client."""
    client: httpx.AsyncClient = request.app.state.http_client
    return HttpChecker(client)


HttpCheckerDependency = Annotated[HttpChecker, Depends(get_http_checker)]
