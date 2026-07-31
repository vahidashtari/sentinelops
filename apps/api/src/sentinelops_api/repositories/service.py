import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops_api.exceptions import ServiceAlreadyExistsError
from sentinelops_api.models import CheckResult, Service
from sentinelops_api.schemas import (
    CheckStatus,
    ServiceCreate,
    ServiceOverviewRead,
    ServiceRead,
    ServiceStatus,
    ServiceUpdate,
)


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

    async def list_overview(self) -> list[ServiceOverviewRead]:
        """Return every service with one efficiently selected latest check."""

        ranked_checks = select(
            CheckResult.service_id.label("service_id"),
            CheckResult.status.label("check_status"),
            CheckResult.status_code.label("status_code"),
            CheckResult.response_time_ms.label("response_time_ms"),
            CheckResult.checked_at.label("checked_at"),
            func.row_number()
            .over(
                partition_by=CheckResult.service_id,
                order_by=(CheckResult.checked_at.desc(), CheckResult.id.desc()),
            )
            .label("position"),
        ).subquery()
        statement = (
            select(
                Service,
                ranked_checks.c.check_status,
                ranked_checks.c.status_code,
                ranked_checks.c.response_time_ms,
                ranked_checks.c.checked_at,
            )
            .outerjoin(
                ranked_checks,
                and_(
                    ranked_checks.c.service_id == Service.id,
                    ranked_checks.c.position == 1,
                ),
            )
            .order_by(Service.created_at.asc(), Service.id.asc())
        )
        rows = (await self.session.execute(statement)).all()

        return [
            _build_service_overview(
                service,
                check_status=check_status,
                status_code=status_code,
                response_time_ms=response_time_ms,
                checked_at=checked_at,
            )
            for service, check_status, status_code, response_time_ms, checked_at in rows
        ]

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


def _build_service_overview(
    service: Service,
    *,
    check_status: str | None,
    status_code: int | None,
    response_time_ms: int | None,
    checked_at: datetime | None,
) -> ServiceOverviewRead:
    if not service.is_active:
        current_status = ServiceStatus.PAUSED
    elif check_status == CheckStatus.SUCCESS.value:
        current_status = ServiceStatus.UP
    elif check_status == CheckStatus.FAILURE.value:
        current_status = ServiceStatus.DOWN
    else:
        current_status = ServiceStatus.UNKNOWN

    service_data = ServiceRead.model_validate(service).model_dump()
    return ServiceOverviewRead(
        **service_data,
        current_status=current_status,
        last_checked_at=checked_at,
        last_response_time_ms=response_time_ms,
        last_status_code=status_code,
    )
