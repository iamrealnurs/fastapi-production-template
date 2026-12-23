import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

router = APIRouter(
    tags=["Health"],
)


@router.get("/health/live")
async def liveness() -> dict[str, str]:
    return {
        "status": "alive",
    }


async def check_database(
    request: Request,
) -> bool:
    try:
        async with asyncio.timeout(3):
            async with request.app.state.engine.connect() as connection:
                await connection.execute(
                    text("SELECT 1"),
                )

        return True

    except Exception:
        return False


async def check_redis(
    request: Request,
) -> bool:
    try:
        async with asyncio.timeout(3):
            result = await request.app.state.redis.ping()

        return bool(result)

    except Exception:
        return False


@router.get("/health/ready")
async def readiness(
    request: Request,
) -> JSONResponse:
    database, redis = await asyncio.gather(
        check_database(request),
        check_redis(request),
    )

    healthy = database and redis

    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "healthy" if healthy else "unhealthy",
            "checks": {
                "database": "up" if database else "down",
                "redis": "up" if redis else "down",
            },
        },
    )


@router.get("/health")
async def health(
    request: Request,
) -> JSONResponse:
    return await readiness(request)
