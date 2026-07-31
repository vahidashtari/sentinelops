from celery import Celery

from sentinelops_api.config import get_settings

settings = get_settings()

celery_app = Celery(
    "sentinelops",
    broker=settings.celery_broker_url,
    include=["sentinelops_api.worker.tasks"],
)
celery_app.conf.update(
    accept_content=["json"],
    beat_schedule={
        "dispatch-due-service-checks": {
            "task": "sentinelops.dispatch_due_service_checks",
            "schedule": float(settings.scheduler_poll_seconds),
        }
    },
    broker_connection_retry_on_startup=True,
    enable_utc=True,
    result_backend=None,
    task_ignore_result=True,
    task_serializer="json",
    task_time_limit=30,
    timezone="UTC",
)
