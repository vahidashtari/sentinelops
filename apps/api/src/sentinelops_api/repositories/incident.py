import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops_api.models import Incident
from sentinelops_api.schemas import IncidentStatus


class IncidentRepository:
    """Persistence operations for service incidents."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_open(self, service_id: uuid.UUID) -> Incident | None:
        return await self.session.scalar(
            select(Incident).where(
                Incident.service_id == service_id,
                Incident.status == IncidentStatus.OPEN.value,
            )
        )

    async def create_open(
        self,
        service_id: uuid.UUID,
        started_at: datetime,
    ) -> Incident:
        incident = Incident(
            service_id=service_id,
            status=IncidentStatus.OPEN.value,
            started_at=started_at,
        )
        self.session.add(incident)
        await self.session.flush()
        return incident

    async def resolve(
        self,
        incident: Incident,
        resolved_at: datetime,
    ) -> Incident:
        incident.status = IncidentStatus.RESOLVED.value
        incident.resolved_at = resolved_at
        await self.session.flush()
        return incident

    async def list_all(
        self,
        *,
        status: IncidentStatus | None = None,
        service_id: uuid.UUID | None = None,
    ) -> Sequence[Incident]:
        statement = select(Incident)
        if status is not None:
            statement = statement.where(Incident.status == status.value)
        if service_id is not None:
            statement = statement.where(Incident.service_id == service_id)

        result = await self.session.scalars(
            statement.order_by(Incident.started_at.desc(), Incident.id.desc())
        )
        return result.all()
