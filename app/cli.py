import argparse
import asyncio
import getpass

from pydantic import EmailStr, TypeAdapter

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import (
    create_database_engine,
    create_session_factory,
)
from app.models.user import User
from app.repositories.user import UserRepository


async def create_superuser() -> None:
    email = input("Administrator email: ").strip()

    email_adapter = TypeAdapter(EmailStr)

    email = str(email_adapter.validate_python(email)).lower()

    password = getpass.getpass("Password: ")

    password_confirmation = getpass.getpass("Repeat password: ")

    if password != password_confirmation:
        raise SystemExit("Passwords do not match.")

    if not 12 <= len(password) <= 128:
        raise SystemExit("Password must contain between 12 and 128 characters.")

    settings = get_settings()

    engine = create_database_engine(
        settings,
    )

    session_factory = create_session_factory(
        engine,
    )

    try:
        async with session_factory() as session:
            repository = UserRepository(
                session,
            )

            existing_user = await repository.get_by_email(
                email,
            )

            if existing_user is not None:
                raise SystemExit("User already exists. No changes were made.")

            user = User(
                email=email,
                hashed_password=await hash_password(
                    password,
                ),
                first_name="",
                last_name="",
                is_active=True,
                is_superuser=True,
                is_verified=True,
            )

            session.add(user)

            await session.commit()

            print("Administrator successfully created.")

    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="FastAPI administrative commands.",
    )

    parser.add_argument(
        "command",
        choices=[
            "createsuperuser",
        ],
    )

    args = parser.parse_args()

    if args.command == "createsuperuser":
        asyncio.run(
            create_superuser(),
        )


if __name__ == "__main__":
    main()
