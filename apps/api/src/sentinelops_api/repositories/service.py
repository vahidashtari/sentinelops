import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops_api.exceptions import ServiceAlreadyExistsError
from sentinelops_api.models import Service
from sentinelops_api.schemas import ServiceCreate, ServiceUpdate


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

    async def get_by_id(self, service_id: uuid.UUID) -> Service | None:
        return await self.session.get(Service, service_id)

    async def update(
        self,
        service: Service,
        payload: ServiceUpdate,
    ) -> Service:
        changes = payload.model_dump(exclude_unset=True)

        if payload.name is not None and await self._name_exists(
            payload.name,
            exclude_id=service.id,
        ):
            raise ServiceAlreadyExistsError(payload.name)

        if payload.url is not None:
            changes["url"] = str(payload.url)

        for field, value in changes.items():
            setattr(service, field, value)

        try:
            await self.session.commit()
        except IntegrityError as error:
            await self.session.rollback()
            raise ServiceAlreadyExistsError(payload.name or service.name) from error

        await self.session.refresh(service)
        return service

    async def delete(self, service: Service) -> None:
        await self.session.delete(service)
        await self.session.commit()

    async def _name_exists(
        self,
        name: str,
        *,
        exclude_id: uuid.UUID | None = None,
    ) -> bool:
        statement = select(Service.id).where(Service.name == name)
        if exclude_id is not None:
            statement = statement.where(Service.id != exclude_id)

        service_id = await self.session.scalar(statement)
        return service_id is not None
