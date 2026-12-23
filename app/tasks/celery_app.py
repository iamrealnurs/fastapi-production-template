from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "fastapi_template",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.tasks.example",
    ],
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    broker_connection_retry_on_startup=True,
    result_expires=3600,
    task_soft_time_limit=(settings.celery_task_soft_time_limit),
    task_time_limit=(settings.celery_task_time_limit),
    worker_prefetch_multiplier=1,
    worker_concurrency=(settings.celery_worker_concurrency),
    worker_send_task_events=True,
    task_send_sent_event=True,
    task_track_started=True,
    beat_schedule={
        "periodic-health-task": {
            "task": "app.tasks.example.ping",
            "schedule": 300.0,
        },
    },
)
