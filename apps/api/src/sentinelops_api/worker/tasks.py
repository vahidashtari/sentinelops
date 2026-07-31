import asyncio
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from sentinelops_api.config import get_settings
from sentinelops_api.monitoring.client import create_http_client
from sentinelops_api.monitoring.http_checker import HttpChecker
from sentinelops_api.monitoring.scheduled_checks import (
    ScheduledCheckReport,
    run_scheduled_check,
)
from sentinelops_api.monitoring.service import MonitoringService
from sentinelops_api.repositories import CheckResultRepository, ServiceRepository
from sentinelops_api.worker.celery_app import celery_app


@celery_app.task(name="sentinelops.check_service")
def check_service(service_id: str) -> dict[str, str | None]:
    """Execute one queued service check in a worker process."""

    report = asyncio.run(_check_service(uuid.UUID(service_id)))
    return {
        "state": report.state.value,
        "check_result_id": (
            str(report.check_result_id) if report.check_result_id is not None else None
        ),
    }


@celery_app.task(name="sentinelops.dispatch_due_service_checks")
def dispatch_due_service_checks() -> dict[str, int]:
    """Queue one task for every active service whose check is due."""

    service_ids = asyncio.run(_list_due_service_ids())
    for service_id in service_ids:
        check_service.delay(str(service_id))
    return {"dispatched": len(service_ids)}


async def _check_service(service_id: uuid.UUID) -> ScheduledCheckReport:
    settings = get_settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    try:
        async with (
            session_factory() as session,
            create_http_client(settings) as client,
        ):
            return await run_scheduled_check(
                service_id,
                ServiceRepository(session),
                CheckResultRepository(session),
                MonitoringService(session),
                HttpChecker(client),
            )
    finally:
        await engine.dispose()


async def _list_due_service_ids() -> list[uuid.UUID]:
    settings = get_settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    try:
        async with session_factory() as session:
            repository = CheckResultRepository(session)
            return await repository.list_due_service_ids(datetime.now(UTC))
    finally:
        await engine.dispose()
