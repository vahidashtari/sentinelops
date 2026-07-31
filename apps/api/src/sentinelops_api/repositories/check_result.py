import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops_api.models import CheckResult, Service
from sentinelops_api.monitoring.http_checker import HealthCheckOutcome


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
            checked_at=datetime.now(UTC),
        )
        self.session.add(result)
        await self.session.flush()
        return result

    async def list_recent(
        self,
        service_id: uuid.UUID,
        *,
        limit: int,
    ) -> list[CheckResult]:
        result = await self.session.scalars(
            select(CheckResult)
            .where(CheckResult.service_id == service_id)
            .order_by(CheckResult.checked_at.desc(), CheckResult.id.desc())
            .limit(limit)
        )
        return list(result.all())

    async def list_history(
        self,
        service_id: uuid.UUID,
        *,
        limit: int,
        offset: int,
    ) -> tuple[list[CheckResult], int]:
        total = await self.session.scalar(
            select(func.count(CheckResult.id)).where(
                CheckResult.service_id == service_id
            )
        )
        result = await self.session.scalars(
            select(CheckResult)
            .where(CheckResult.service_id == service_id)
            .order_by(CheckResult.checked_at.desc(), CheckResult.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.all()), total or 0

    async def is_due(self, service: Service, now: datetime) -> bool:
        """Return whether a service has waited its configured interval."""

        last_checked_at = await self.session.scalar(
            select(func.max(CheckResult.checked_at)).where(
                CheckResult.service_id == service.id
            )
        )
        return check_is_due(
            last_checked_at,
            service.check_interval_seconds,
            now,
        )

    async def list_due_service_ids(self, now: datetime) -> list[uuid.UUID]:
        """Find active services whose first or next check is due."""

        statement = (
            select(
                Service.id,
                Service.check_interval_seconds,
                func.max(CheckResult.checked_at).label("last_checked_at"),
            )
            .outerjoin(CheckResult, CheckResult.service_id == Service.id)
            .where(Service.is_active.is_(True))
            .group_by(Service.id, Service.check_interval_seconds)
            .order_by(Service.id)
        )
        rows = (await self.session.execute(statement)).all()
        return [
            service_id
            for service_id, interval_seconds, last_checked_at in rows
            if check_is_due(last_checked_at, interval_seconds, now)
        ]


def check_is_due(
    last_checked_at: datetime | None,
    interval_seconds: int,
    now: datetime,
) -> bool:
    """Apply the scheduling rule independently from the database."""

    if last_checked_at is None:
        return True

    comparable_now = now
    if last_checked_at.tzinfo is None and now.tzinfo is not None:
        comparable_now = now.replace(tzinfo=None)

    return last_checked_at + timedelta(seconds=interval_seconds) <= comparable_now
