from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        self.session = session

    async def get_by_id(
        self,
        user_id: UUID,
    ) -> User | None:
        return await self.session.get(
            User,
            user_id,
        )

    async def get_by_email(
        self,
        email: str,
    ) -> User | None:
        statement = select(User).where(
            User.email == email.strip().lower(),
        )

        result = await self.session.execute(
            statement,
        )

        return result.scalar_one_or_none()

    async def list_users(
        self,
        *,
        offset: int = 0,
        limit: int = 100,
    ) -> Sequence[User]:
        statement = (
            select(User)
            .order_by(
                User.created_at.desc(),
                User.id,
            )
            .offset(offset)
            .limit(limit)
        )

        result = await self.session.execute(
            statement,
        )

        return result.scalars().all()

    def add(
        self,
        user: User,
    ) -> None:
        self.session.add(user)
