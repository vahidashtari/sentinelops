import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops_api.exceptions import ServiceNotFoundError
from sentinelops_api.incidents import IncidentManager
from sentinelops_api.models import CheckResult, Service
from sentinelops_api.monitoring.http_checker import HealthCheckOutcome
from sentinelops_api.repositories import CheckResultRepository, IncidentRepository


class MonitoringService:
    """Atomically persist a check and update its incident lifecycle."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.check_results = CheckResultRepository(session)
        self.incident_manager = IncidentManager(
            self.check_results,
            IncidentRepository(session),
        )

    async def record_check(
        self,
        service_id: uuid.UUID,
        outcome: HealthCheckOutcome,
    ) -> CheckResult:
        service = await self.session.scalar(
            select(Service).where(Service.id == service_id).with_for_update()
        )
        if service is None:
            raise ServiceNotFoundError

        try:
            result = await self.check_results.create(service_id, outcome)
            await self.incident_manager.evaluate(service_id)
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

        await self.session.refresh(result)
        return result
