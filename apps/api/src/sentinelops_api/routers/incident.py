import uuid
from collections.abc import Sequence

from fastapi import APIRouter

from sentinelops_api.dependencies import IncidentRepositoryDependency
from sentinelops_api.models import Incident
from sentinelops_api.schemas import IncidentRead, IncidentStatus

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get(
    "",
    response_model=list[IncidentRead],
    summary="List service incidents",
)
async def list_incidents(
    repository: IncidentRepositoryDependency,
    status: IncidentStatus | None = None,
    service_id: uuid.UUID | None = None,
) -> Sequence[Incident]:
    return await repository.list_all(status=status, service_id=service_id)
