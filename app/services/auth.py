import hmac
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    InvalidTokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.auth_session import AuthSession
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import LoginRequest, TokenPair
from app.schemas.user import UserCreate


def unauthorized(
    detail: str = "Invalid authentication credentials.",
) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={
            "WWW-Authenticate": "Bearer",
        },
    )


class AuthService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
    ) -> None:
        self.session = session
        self.settings = settings
        self.users = UserRepository(session)

    async def register(
        self,
        data: UserCreate,
    ) -> User:
        email = str(data.email).strip().lower()

        if await self.users.get_by_email(email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User with this email already exists.",
            )

        user = User(
            email=email,
            hashed_password=await hash_password(
                data.password,
            ),
            first_name=data.first_name.strip(),
            last_name=data.last_name.strip(),
            is_active=True,
            is_superuser=False,
            is_verified=False,
        )

        self.users.add(user)

        try:
            await self.session.commit()
        except IntegrityError as error:
            await self.session.rollback()

            if await self.users.get_by_email(email):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="User with this email already exists.",
                ) from error

            raise

        await self.session.refresh(user)

        return user

    async def login(
        self,
        data: LoginRequest,
    ) -> TokenPair:
        user = await self.users.get_by_email(
            str(data.email),
        )

        password_hash = (
            user.hashed_password if user is not None else DUMMY_PASSWORD_HASH
        )

        valid_password = await verify_password(
            data.password,
            password_hash,
        )

        if user is None or not valid_password or not user.is_active:
            raise unauthorized()

        return await self.create_session(user)

    async def create_session(
        self,
        user: User,
    ) -> TokenPair:
        session_id = uuid.uuid4()

        expires_at = datetime.now(UTC) + timedelta(
            days=self.settings.refresh_token_expire_days,
        )

        refresh_token = create_refresh_token(
            settings=self.settings,
            user_id=user.id,
            session_id=session_id,
            expires_at=expires_at,
        )

        auth_session = AuthSession(
            id=session_id,
            user_id=user.id,
            refresh_token_hash=hash_refresh_token(
                refresh_token,
            ),
            expires_at=expires_at,
        )

        self.session.add(auth_session)

        await self.session.commit()

        access_token = create_access_token(
            settings=self.settings,
            user_id=user.id,
            session_id=session_id,
            session_expires_at=expires_at,
        )

        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def refresh(
        self,
        refresh_token: str,
    ) -> TokenPair:
        try:
            claims = decode_token(
                refresh_token,
                settings=self.settings,
                expected_type="refresh",
            )
        except InvalidTokenError as error:
            raise unauthorized() from error

        statement = (
            select(AuthSession)
            .where(
                AuthSession.id == claims.session_id,
                AuthSession.user_id == claims.user_id,
            )
            .with_for_update()
        )

        result = await self.session.execute(
            statement,
        )

        auth_session = result.scalar_one_or_none()

        now = datetime.now(UTC)

        if (
            auth_session is None
            or auth_session.revoked_at is not None
            or auth_session.expires_at <= now
        ):
            raise unauthorized("Session is no longer active.")

        received_hash = hash_refresh_token(
            refresh_token,
        )

        if not hmac.compare_digest(
            auth_session.refresh_token_hash,
            received_hash,
        ):
            auth_session.revoked_at = now

            await self.session.commit()

            raise unauthorized("Refresh token reuse detected.")

        user = await self.users.get_by_id(
            claims.user_id,
        )

        if user is None or not user.is_active:
            auth_session.revoked_at = now

            await self.session.commit()

            raise unauthorized()

        new_refresh_token = create_refresh_token(
            settings=self.settings,
            user_id=user.id,
            session_id=auth_session.id,
            expires_at=auth_session.expires_at,
        )

        auth_session.refresh_token_hash = hash_refresh_token(
            new_refresh_token,
        )

        access_token = create_access_token(
            settings=self.settings,
            user_id=user.id,
            session_id=auth_session.id,
            session_expires_at=auth_session.expires_at,
        )

        await self.session.commit()

        return TokenPair(
            access_token=access_token,
            refresh_token=new_refresh_token,
        )

    async def logout(
        self,
        refresh_token: str,
    ) -> None:
        try:
            claims = decode_token(
                refresh_token,
                settings=self.settings,
                expected_type="refresh",
            )
        except InvalidTokenError as error:
            raise unauthorized() from error

        statement = (
            select(AuthSession)
            .where(
                AuthSession.id == claims.session_id,
                AuthSession.user_id == claims.user_id,
            )
            .with_for_update()
        )

        result = await self.session.execute(
            statement,
        )

        auth_session = result.scalar_one_or_none()

        if auth_session is not None and auth_session.revoked_at is None:
            auth_session.revoked_at = datetime.now(UTC)

        await self.session.commit()
