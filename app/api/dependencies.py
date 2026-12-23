from datetime import UTC, datetime
from typing import Annotated, cast

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import (
    InvalidTokenError,
    decode_token,
)
from app.db.session import get_db_session
from app.models.auth_session import AuthSession
from app.models.user import User
from app.services.auth import (
    AuthService,
    unauthorized,
)

bearer_scheme = HTTPBearer(
    auto_error=False,
)


def get_app_settings(
    request: Request,
) -> Settings:
    return cast(
        Settings,
        request.app.state.settings,
    )


SessionDependency = Annotated[
    AsyncSession,
    Depends(get_db_session),
]

SettingsDependency = Annotated[
    Settings,
    Depends(get_app_settings),
]


def get_auth_service(
    session: SessionDependency,
    settings: SettingsDependency,
) -> AuthService:
    return AuthService(
        session=session,
        settings=settings,
    )


AuthServiceDependency = Annotated[
    AuthService,
    Depends(get_auth_service),
]


async def get_current_user(
    session: SessionDependency,
    settings: SettingsDependency,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> User:
    if credentials is None:
        raise unauthorized()

    try:
        claims = decode_token(
            credentials.credentials,
            settings=settings,
            expected_type="access",
        )
    except InvalidTokenError as error:
        raise unauthorized() from error

    statement = (
        select(User)
        .join(
            AuthSession,
            AuthSession.user_id == User.id,
        )
        .where(
            User.id == claims.user_id,
            User.is_active.is_(True),
            AuthSession.id == claims.session_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > datetime.now(UTC),
        )
    )

    result = await session.execute(
        statement,
    )

    user = result.scalar_one_or_none()

    if user is None:
        raise unauthorized()

    return user


CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]


def require_superuser(
    user: CurrentUser,
) -> User:
    if not user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )

    return user


CurrentSuperuser = Annotated[
    User,
    Depends(require_superuser),
]
