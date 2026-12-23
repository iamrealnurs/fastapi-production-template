import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.cache.redis import create_redis_client
from app.core.logging import configure_logging
from app.db.session import (
    create_database_engine,
    create_session_factory,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(
    app: FastAPI,
) -> AsyncIterator[None]:
    settings = app.state.settings

    configure_logging(settings)

    engine = create_database_engine(settings)
    redis = create_redis_client(settings)

    app.state.engine = engine
    app.state.session_factory = create_session_factory(
        engine,
    )
    app.state.redis = redis

    logger.info("Application startup completed.")

    try:
        yield
    finally:
        try:
            await redis.aclose()
        finally:
            await engine.dispose()

        logger.info("Application shutdown completed.")
