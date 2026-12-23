import logging
from datetime import UTC, datetime

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    name="app.tasks.example.ping",
    ignore_result=False,
)
def ping() -> dict[str, str]:
    logger.info("Celery worker is running.")

    return {
        "status": "ok",
        "timestamp": datetime.now(UTC).isoformat(),
    }


@celery_app.task(
    name="app.tasks.example.add",
    ignore_result=False,
)
def add(
    first: int,
    second: int,
) -> int:
    result = first + second

    logger.info("Calculation completed.")

    return result
