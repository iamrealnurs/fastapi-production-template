from fastapi import APIRouter

router = APIRouter()


@router.get(
    "/ping",
    tags=["System"],
)
async def ping() -> dict[str, str]:
    return {
        "message": "pong",
    }
