import asyncio
import os
import selectors
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env", override=False)

EXPECTED_DATABASE = "oyoon_alhamran_test"
EXPECTED_USER = "oyoon_migrator"


def get_database_url() -> str:
    database_url = os.getenv("MIGRATION_DATABASE_URL")

    if not database_url:
        raise RuntimeError("MIGRATION_DATABASE_URL is missing")

    parsed_url = make_url(database_url)

    if parsed_url.database != EXPECTED_DATABASE:
        raise RuntimeError("Database is not approved for seeding")

    if parsed_url.username != EXPECTED_USER:
        raise RuntimeError("Database user is not approved for seeding")

    return parsed_url.set(
        drivername="postgresql+asyncpg"
    ).render_as_string(hide_password=False)


async def main() -> None:
    database_url = get_database_url()

    from app.services.permission_service import seed_permissions

    engine = create_async_engine(
        database_url,
        pool_pre_ping=True,
    )

    SessionLocal = async_sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    try:
        async with SessionLocal.begin() as session:
            result = await session.execute(
                text("""
                    SELECT
                        current_database(),
                        current_user,
                        has_table_privilege(
                            current_user,
                            'identity.permissions',
                            'INSERT'
                        )
                """)
            )

            database, user, can_insert = result.one()

            if database != EXPECTED_DATABASE:
                raise RuntimeError("Connected database is not approved")

            if user != EXPECTED_USER:
                raise RuntimeError("Connected user is not approved")

            if not can_insert:
                raise RuntimeError("INSERT privilege is missing")

            await seed_permissions(session)

        print("Permissions seeded successfully.")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    loop_factory = lambda: asyncio.SelectorEventLoop(
        selectors.SelectSelector()
    )

    asyncio.run(main(), loop_factory=loop_factory)
