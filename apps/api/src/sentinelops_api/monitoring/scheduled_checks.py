import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from sentinelops_api.exceptions import ServiceNotFoundError, UnsafeTargetError
from sentinelops_api.monitoring.http_checker import HealthCheckOutcome, HttpChecker
from sentinelops_api.monitoring.service import MonitoringService
from sentinelops_api.repositories import CheckResultRepository, ServiceRepository
from sentinelops_api.schemas import CheckStatus


class ScheduledCheckState(StrEnum):
    """Possible outcomes of attempting a scheduled service check."""

    CHECKED = "checked"
    SERVICE_NOT_FOUND = "service_not_found"
    SERVICE_INACTIVE = "service_inactive"
    NOT_DUE = "not_due"


@dataclass(frozen=True, slots=True)
class ScheduledCheckReport:
    """Small serializable-friendly report returned to the Celery task."""

    state: ScheduledCheckState
    check_result_id: uuid.UUID | None = None


async def run_scheduled_check(
    service_id: uuid.UUID,
    service_repository: ServiceRepository,
    check_result_repository: CheckResultRepository,
    monitoring_service: MonitoringService,
    checker: HttpChecker,
    *,
    now: datetime | None = None,
) -> ScheduledCheckReport:
    """Check one active service only when its interval has elapsed."""

    service = await service_repository.get_by_id(service_id)
    if service is None:
        return ScheduledCheckReport(ScheduledCheckState.SERVICE_NOT_FOUND)

    if not service.is_active:
        return ScheduledCheckReport(ScheduledCheckState.SERVICE_INACTIVE)

    checked_at = now or datetime.now(UTC)
    if not await check_result_repository.is_due(service, checked_at):
        return ScheduledCheckReport(ScheduledCheckState.NOT_DUE)

    try:
        outcome = await checker.check(service.url)
    except UnsafeTargetError:
        outcome = HealthCheckOutcome(
            status=CheckStatus.FAILURE,
            status_code=None,
            response_time_ms=0,
            error_message="Service target is not publicly routable.",
        )

    try:
        result = await monitoring_service.record_check(service.id, outcome)
    except ServiceNotFoundError:
        return ScheduledCheckReport(ScheduledCheckState.SERVICE_NOT_FOUND)
    return ScheduledCheckReport(
        state=ScheduledCheckState.CHECKED,
        check_result_id=result.id,
    )
