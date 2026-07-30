from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops_api.exceptions import ServiceAlreadyExistsError
from sentinelops_api.models import Service
from sentinelops_api.schemas import ServiceCreate


class ServiceRepository:
    """Persistence operations for monitored services."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, payload: ServiceCreate) -> Service:
        if await self._name_exists(payload.name):
            raise ServiceAlreadyExistsError(payload.name)

        service = Service(
            name=payload.name,
            url=str(payload.url),
            check_interval_seconds=payload.check_interval_seconds,
        )
        self.session.add(service)

        try:
            await self.session.commit()
        except IntegrityError as error:
            await self.session.rollback()
            raise ServiceAlreadyExistsError(payload.name) from error

        await self.session.refresh(service)
        return service

    async def list_all(self) -> Sequence[Service]:
        result = await self.session.scalars(
            select(Service).order_by(Service.created_at.asc(), Service.id.asc())
        )
        return result.all()

    async def _name_exists(self, name: str) -> bool:
        service_id = await self.session.scalar(
            select(Service.id).where(Service.name == name)
        )
        return service_id is not None
