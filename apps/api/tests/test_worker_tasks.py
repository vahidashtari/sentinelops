import uuid

from sentinelops_api.monitoring.scheduled_checks import (
    ScheduledCheckReport,
    ScheduledCheckState,
)
from sentinelops_api.worker import tasks
from sentinelops_api.worker.celery_app import celery_app


def test_celery_uses_json_and_periodic_dispatch() -> None:
    schedule = celery_app.conf.beat_schedule["dispatch-due-service-checks"]

    assert celery_app.conf.task_serializer == "json"
    assert celery_app.conf.accept_content == ["json"]
    assert schedule["task"] == "sentinelops.dispatch_due_service_checks"
    assert schedule["schedule"] == 10.0


def test_check_service_task_returns_serializable_report(monkeypatch) -> None:
    service_id = uuid.uuid4()
    result_id = uuid.uuid4()

    async def fake_check(_service_id: uuid.UUID) -> ScheduledCheckReport:
        return ScheduledCheckReport(ScheduledCheckState.CHECKED, result_id)

    monkeypatch.setattr(tasks, "_check_service", fake_check)

    result = tasks.check_service.run(str(service_id))

    assert result == {
        "state": "checked",
        "check_result_id": str(result_id),
    }


def test_dispatch_task_queues_each_due_service(monkeypatch) -> None:
    service_ids = [uuid.uuid4(), uuid.uuid4()]
    queued_ids: list[str] = []

    async def fake_list_due_service_ids() -> list[uuid.UUID]:
        return service_ids

    monkeypatch.setattr(tasks, "_list_due_service_ids", fake_list_due_service_ids)
    monkeypatch.setattr(tasks.check_service, "delay", queued_ids.append)

    result = tasks.dispatch_due_service_checks.run()

    assert result == {"dispatched": 2}
    assert queued_ids == [str(service_id) for service_id in service_ids]
