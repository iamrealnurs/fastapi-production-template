import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

import jwt
from fastapi.concurrency import run_in_threadpool
from pwdlib import PasswordHash

from app.core.config import Settings

TokenKind = Literal["access", "refresh"]

password_hasher = PasswordHash.recommended()

DUMMY_PASSWORD_HASH = password_hasher.hash("dummy-password-used-for-timing-mitigation")


class InvalidTokenError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class TokenClaims:
    user_id: uuid.UUID
    session_id: uuid.UUID
    token_id: uuid.UUID
    token_type: TokenKind


async def hash_password(password: str) -> str:
    return await run_in_threadpool(
        password_hasher.hash,
        password,
    )


async def verify_password(
    password: str,
    password_hash: str,
) -> bool:
    return await run_in_threadpool(
        password_hasher.verify,
        password,
        password_hash,
    )


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8"),
    ).hexdigest()


def create_token(
    *,
    settings: Settings,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    token_type: TokenKind,
    expires_at: datetime,
) -> str:
    now = datetime.now(UTC)

    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "jti": str(uuid.uuid4()),
        "type": token_type,
        "iss": "fastapi-template",
        "aud": "fastapi-api",
        "iat": now,
        "nbf": now,
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        settings.secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def create_access_token(
    *,
    settings: Settings,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    session_expires_at: datetime,
) -> str:
    expires_at = min(
        session_expires_at,
        datetime.now(UTC)
        + timedelta(
            minutes=settings.access_token_expire_minutes,
        ),
    )

    return create_token(
        settings=settings,
        user_id=user_id,
        session_id=session_id,
        token_type="access",
        expires_at=expires_at,
    )


def create_refresh_token(
    *,
    settings: Settings,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    expires_at: datetime,
) -> str:
    return create_token(
        settings=settings,
        user_id=user_id,
        session_id=session_id,
        token_type="refresh",
        expires_at=expires_at,
    )


def decode_token(
    token: str,
    *,
    settings: Settings,
    expected_type: TokenKind,
) -> TokenClaims:
    try:
        payload = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=[
                settings.jwt_algorithm,
            ],
            issuer="fastapi-template",
            audience="fastapi-api",
            options={
                "require": [
                    "sub",
                    "sid",
                    "jti",
                    "type",
                    "iss",
                    "aud",
                    "iat",
                    "nbf",
                    "exp",
                ],
            },
        )

        token_type = payload["type"]

        if token_type != expected_type:
            raise InvalidTokenError("Unexpected token type.")

        return TokenClaims(
            user_id=uuid.UUID(payload["sub"]),
            session_id=uuid.UUID(payload["sid"]),
            token_id=uuid.UUID(payload["jti"]),
            token_type=expected_type,
        )

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
    ) as error:
        raise InvalidTokenError("Invalid or expired token.") from error
