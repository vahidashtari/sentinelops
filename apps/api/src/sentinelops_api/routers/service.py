from collections.abc import Sequence

from fastapi import APIRouter, HTTPException, status

from sentinelops_api.dependencies import ServiceRepositoryDependency
from sentinelops_api.exceptions import ServiceAlreadyExistsError
from sentinelops_api.models import Service
from sentinelops_api.schemas import ServiceCreate, ServiceRead

router = APIRouter(prefix="/services", tags=["services"])


@router.post(
    "",
    response_model=ServiceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a monitored service",
)
async def create_service(
    payload: ServiceCreate,
    repository: ServiceRepositoryDependency,
) -> Service:
    try:
        return await repository.create(payload)
    except ServiceAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.get(
    "",
    response_model=list[ServiceRead],
    summary="List monitored services",
)
async def list_services(
    repository: ServiceRepositoryDependency,
) -> Sequence[Service]:
    return await repository.list_all()
