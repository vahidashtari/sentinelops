import uuid
from collections.abc import Sequence

from fastapi import APIRouter, HTTPException, Query, Response, status

from sentinelops_api.dependencies import (
    CheckResultRepositoryDependency,
    HttpCheckerDependency,
    MonitoringServiceDependency,
    ServiceRepositoryDependency,
)
from sentinelops_api.exceptions import (
    ServiceAlreadyExistsError,
    ServiceNotFoundError,
    UnsafeTargetError,
)
from sentinelops_api.models import CheckResult, Service
from sentinelops_api.schemas import (
    CheckHistoryRead,
    CheckResultRead,
    ServiceCreate,
    ServiceOverviewRead,
    ServiceRead,
    ServiceUpdate,
)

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


@router.get(
    "/overview",
    response_model=list[ServiceOverviewRead],
    summary="List dashboard-ready service states",
)
async def list_service_overview(
    repository: ServiceRepositoryDependency,
) -> list[ServiceOverviewRead]:
    return await repository.list_overview()


@router.post(
    "/{service_id}/checks",
    response_model=CheckResultRead,
    status_code=status.HTTP_201_CREATED,
    summary="Run a manual health check",
)
async def run_service_check(
    service_id: uuid.UUID,
    service_repository: ServiceRepositoryDependency,
    monitoring_service: MonitoringServiceDependency,
    checker: HttpCheckerDependency,
) -> CheckResult:
    service = await _get_service_or_404(service_id, service_repository)

    try:
        outcome = await checker.check(service.url)
    except UnsafeTargetError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error

    try:
        return await monitoring_service.record_check(service.id, outcome)
    except ServiceNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error


@router.get(
    "/{service_id}/checks",
    response_model=CheckHistoryRead,
    summary="List a service's check history",
)
async def list_service_checks(
    service_id: uuid.UUID,
    service_repository: ServiceRepositoryDependency,
    check_result_repository: CheckResultRepositoryDependency,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> CheckHistoryRead:
    await _get_service_or_404(service_id, service_repository)
    items, total = await check_result_repository.list_history(
        service_id,
        limit=limit,
        offset=offset,
    )
    return CheckHistoryRead(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{service_id}",
    response_model=ServiceRead,
    summary="Get a monitored service",
)
async def get_service(
    service_id: uuid.UUID,
    repository: ServiceRepositoryDependency,
) -> Service:
    return await _get_service_or_404(service_id, repository)


@router.patch(
    "/{service_id}",
    response_model=ServiceRead,
    summary="Update a monitored service",
)
async def update_service(
    service_id: uuid.UUID,
    payload: ServiceUpdate,
    repository: ServiceRepositoryDependency,
) -> Service:
    service = await _get_service_or_404(service_id, repository)

    try:
        return await repository.update(service, payload)
    except ServiceAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.delete(
    "/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a monitored service",
)
async def delete_service(
    service_id: uuid.UUID,
    repository: ServiceRepositoryDependency,
) -> Response:
    service = await _get_service_or_404(service_id, repository)
    await repository.delete(service)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


async def _get_service_or_404(
    service_id: uuid.UUID,
    repository: ServiceRepositoryDependency,
) -> Service:
    service = await repository.get_by_id(service_id)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found.",
        )
    return service
