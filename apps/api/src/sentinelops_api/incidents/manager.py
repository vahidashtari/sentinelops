import uuid

from sentinelops_api.repositories import CheckResultRepository, IncidentRepository
from sentinelops_api.schemas import CheckStatus

FAILURES_TO_OPEN = 3
SUCCESSES_TO_RESOLVE = 2


class IncidentManager:
    """Apply incident lifecycle rules to persisted check history."""

    def __init__(
        self,
        check_result_repository: CheckResultRepository,
        incident_repository: IncidentRepository,
    ) -> None:
        self.check_results = check_result_repository
        self.incidents = incident_repository

    async def evaluate(self, service_id: uuid.UUID) -> None:
        open_incident = await self.incidents.get_open(service_id)

        if open_incident is None:
            recent_checks = await self.check_results.list_recent(
                service_id,
                limit=FAILURES_TO_OPEN,
            )
            if len(recent_checks) != FAILURES_TO_OPEN:
                return
            if any(
                check.status != CheckStatus.FAILURE.value for check in recent_checks
            ):
                return

            await self.incidents.create_open(
                service_id,
                started_at=recent_checks[-1].checked_at,
            )
            return

        recent_checks = await self.check_results.list_recent(
            service_id,
            limit=SUCCESSES_TO_RESOLVE,
        )
        if len(recent_checks) != SUCCESSES_TO_RESOLVE:
            return
        if any(check.status != CheckStatus.SUCCESS.value for check in recent_checks):
            return

        await self.incidents.resolve(
            open_incident,
            resolved_at=recent_checks[0].checked_at,
        )
