from typing import cast

from fastapi import Request
from redis.asyncio import Redis

from app.core.config import Settings


def create_redis_client(
    settings: Settings,
) -> Redis:
    return cast(
        Redis,
        Redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
            health_check_interval=30,
        ),
    )


def get_redis(
    request: Request,
) -> Redis:
    return cast(
        Redis,
        request.app.state.redis,
    )
