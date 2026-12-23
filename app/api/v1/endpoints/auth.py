from fastapi import APIRouter, status

from app.api.dependencies import AuthServiceDependency
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    TokenPair,
)
from app.schemas.user import UserCreate, UserRead

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: UserCreate,
    service: AuthServiceDependency,
) -> User:
    return await service.register(data)


@router.post(
    "/login",
    response_model=TokenPair,
)
async def login(
    data: LoginRequest,
    service: AuthServiceDependency,
) -> TokenPair:
    return await service.login(data)


@router.post(
    "/refresh",
    response_model=TokenPair,
)
async def refresh(
    data: RefreshRequest,
    service: AuthServiceDependency,
) -> TokenPair:
    return await service.refresh(
        data.refresh_token,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
)
async def logout(
    data: RefreshRequest,
    service: AuthServiceDependency,
) -> MessageResponse:
    await service.logout(
        data.refresh_token,
    )

    return MessageResponse(
        message="Successfully logged out.",
    )
