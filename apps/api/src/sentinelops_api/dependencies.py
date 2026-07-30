from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops_api.database import get_session
from sentinelops_api.repositories import ServiceRepository

DatabaseSession = Annotated[AsyncSession, Depends(get_session)]


def get_service_repository(session: DatabaseSession) -> ServiceRepository:
    """Build a repository around the request's database session."""
    return ServiceRepository(session)


ServiceRepositoryDependency = Annotated[
    ServiceRepository,
    Depends(get_service_repository),
]
