import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops_api.models import CheckResult
from sentinelops_api.monitoring import HealthCheckOutcome


class CheckResultRepository:
    """Persistence operations for health-check outcomes."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        service_id: uuid.UUID,
        outcome: HealthCheckOutcome,
    ) -> CheckResult:
        result = CheckResult(
            service_id=service_id,
            status=outcome.status.value,
            status_code=outcome.status_code,
            response_time_ms=outcome.response_time_ms,
            error_message=outcome.error_message,
        )
        self.session.add(result)
        await self.session.commit()
        await self.session.refresh(result)
        return result
