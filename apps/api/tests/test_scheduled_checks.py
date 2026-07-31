import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from sentinelops_api.database import Base
from sentinelops_api.exceptions import UnsafeTargetError
from sentinelops_api.models import CheckResult, Service
from sentinelops_api.monitoring.http_checker import HealthCheckOutcome
from sentinelops_api.monitoring.scheduled_checks import (
    ScheduledCheckState,
    run_scheduled_check,
)
from sentinelops_api.repositories import CheckResultRepository
from sentinelops_api.repositories.check_result import check_is_due
from sentinelops_api.schemas import CheckStatus


class StubServiceRepository:
    def __init__(self, service) -> None:
        self.service = service

    async def get_by_id(self, _service_id: uuid.UUID):
        return self.service


class StubCheckResultRepository:
    def __init__(self, *, due: bool = True) -> None:
        self.due = due

    async def is_due(self, _service, _now: datetime) -> bool:
        return self.due


class StubMonitoringService:
    def __init__(self) -> None:
        self.recorded_outcome: HealthCheckOutcome | None = None
        self.result_id = uuid.uuid4()

    async def record_check(
        self,
        _service_id: uuid.UUID,
        outcome: HealthCheckOutcome,
    ):
        self.recorded_outcome = outcome
        return SimpleNamespace(id=self.result_id)


class StubChecker:
    def __init__(
        self,
        outcome: HealthCheckOutcome | None = None,
        *,
        unsafe: bool = False,
    ) -> None:
        self.outcome = outcome
        self.unsafe = unsafe
        self.was_called = False

    async def check(self, _url: str) -> HealthCheckOutcome:
        self.was_called = True
        if self.unsafe:
            raise UnsafeTargetError
        assert self.outcome is not None
        return self.outcome


def make_service(*, is_active: bool = True):
    return SimpleNamespace(
        id=uuid.uuid4(),
        is_active=is_active,
        url="https://example.com/",
    )


def test_scheduled_check_persists_due_service_result() -> None:
    service = make_service()
    outcome = HealthCheckOutcome(CheckStatus.SUCCESS, 200, 25, None)
    result_repository = StubCheckResultRepository()
    monitoring_service = StubMonitoringService()
    checker = StubChecker(outcome)

    report = asyncio.run(
        run_scheduled_check(
            service.id,
            StubServiceRepository(service),
            result_repository,
            monitoring_service,
            checker,
        )
    )

    assert report.state is ScheduledCheckState.CHECKED
    assert report.check_result_id == monitoring_service.result_id
    assert monitoring_service.recorded_outcome == outcome


def test_scheduled_check_skips_inactive_service() -> None:
    service = make_service(is_active=False)
    checker = StubChecker()

    report = asyncio.run(
        run_scheduled_check(
            service.id,
            StubServiceRepository(service),
            StubCheckResultRepository(),
            StubMonitoringService(),
            checker,
        )
    )

    assert report.state is ScheduledCheckState.SERVICE_INACTIVE
    assert checker.was_called is False


def test_scheduled_check_rechecks_due_state_before_request() -> None:
    service = make_service()
    checker = StubChecker()

    report = asyncio.run(
        run_scheduled_check(
            service.id,
            StubServiceRepository(service),
            StubCheckResultRepository(due=False),
            StubMonitoringService(),
            checker,
        )
    )

    assert report.state is ScheduledCheckState.NOT_DUE
    assert checker.was_called is False


def test_scheduled_check_records_unsafe_target_as_failure() -> None:
    service = make_service()
    monitoring_service = StubMonitoringService()

    report = asyncio.run(
        run_scheduled_check(
            service.id,
            StubServiceRepository(service),
            StubCheckResultRepository(),
            monitoring_service,
            StubChecker(unsafe=True),
        )
    )

    assert report.state is ScheduledCheckState.CHECKED
    assert monitoring_service.recorded_outcome is not None
    assert monitoring_service.recorded_outcome.status is CheckStatus.FAILURE
    assert (
        monitoring_service.recorded_outcome.error_message
        == "Service target is not publicly routable."
    )


def test_check_is_due_applies_service_interval() -> None:
    now = datetime(2026, 7, 31, 10, 0, tzinfo=UTC)

    assert check_is_due(None, 60, now) is True
    assert check_is_due(now - timedelta(seconds=60), 60, now) is True
    assert check_is_due(now - timedelta(seconds=59), 60, now) is False


def test_repository_lists_only_active_due_services(tmp_path) -> None:
    async def scenario() -> tuple[list[uuid.UUID], uuid.UUID]:
        engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'scheduler.db'}")
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        now = datetime(2026, 7, 31, 10, 0, tzinfo=UTC)

        try:
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)

            async with session_factory() as session:
                due_service = Service(
                    name="Due API",
                    url="https://due.example.com",
                    check_interval_seconds=60,
                )
                recent_service = Service(
                    name="Recent API",
                    url="https://recent.example.com",
                    check_interval_seconds=60,
                )
                inactive_service = Service(
                    name="Paused API",
                    url="https://paused.example.com",
                    check_interval_seconds=60,
                    is_active=False,
                )
                session.add_all([due_service, recent_service, inactive_service])
                await session.flush()
                session.add(
                    CheckResult(
                        service_id=recent_service.id,
                        status="success",
                        status_code=200,
                        response_time_ms=20,
                        checked_at=now - timedelta(seconds=10),
                    )
                )
                await session.commit()

                repository = CheckResultRepository(session)
                due_ids = await repository.list_due_service_ids(now)
                return due_ids, due_service.id
        finally:
            await engine.dispose()

    due_ids, expected_id = asyncio.run(scenario())

    assert due_ids == [expected_id]
