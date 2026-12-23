from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import (
    CurrentSuperuser,
    CurrentUser,
    SessionDependency,
)
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserRead, UserUpdate

router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


@router.get(
    "/me",
    response_model=UserRead,
)
async def get_me(
    user: CurrentUser,
) -> User:
    return user


@router.patch(
    "/me",
    response_model=UserRead,
)
async def update_me(
    data: UserUpdate,
    user: CurrentUser,
    session: SessionDependency,
) -> User:
    values = data.model_dump(
        exclude_unset=True,
        exclude_none=True,
    )

    for field, value in values.items():
        setattr(
            user,
            field,
            value.strip(),
        )

    await session.commit()
    await session.refresh(user)

    return user


@router.get(
    "/",
    response_model=list[UserRead],
)
async def list_users(
    session: SessionDependency,
    administrator: CurrentSuperuser,
    offset: Annotated[
        int,
        Query(ge=0),
    ] = 0,
    limit: Annotated[
        int,
        Query(ge=1, le=100),
    ] = 20,
) -> Sequence[User]:
    repository = UserRepository(
        session,
    )

    return await repository.list_users(
        offset=offset,
        limit=limit,
    )
