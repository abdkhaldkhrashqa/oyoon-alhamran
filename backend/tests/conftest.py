import os
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import get_current_user
from app.db.session import get_db
from app.main import app
from app.models.role import Role
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.user_role import UserRole
from tests.helpers.cleanup import purge_user
from scripts.assert_test_db import assert_test_databases


EXPECTED_DATABASE = "oyoon_alhamran_test"


def _validated_url(variable_name: str) -> str:
    assert_test_databases()

    value = os.environ.get(variable_name)
    if not value:
        raise RuntimeError(f"{variable_name} is not configured")

    from sqlalchemy.engine import make_url

    parsed = make_url(value)
    if parsed.database != EXPECTED_DATABASE:
        raise RuntimeError("Refusing to connect outside the test database")

    return value


@dataclass(frozen=True)
class TestUser:
    id: uuid.UUID
    auth_user_id: uuid.UUID
    username: str


@pytest_asyncio.fixture(scope="function")
async def admin_engine():
    engine = create_async_engine(
        _validated_url("MIGRATION_DATABASE_URL"),
        pool_pre_ping=True,
    )
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def app_engine():
    engine = create_async_engine(
        _validated_url("TEST_DATABASE_URL"),
        pool_pre_ping=True,
    )
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def admin_conn(admin_engine):
    async with admin_engine.connect() as conn:
        yield conn


@pytest_asyncio.fixture(scope="function")
async def db_session(app_engine):
    factory = async_sessionmaker(
        app_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with factory() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def make_user(admin_conn):
    created_users = []

    async def factory(role_names=None):
        user_id = uuid.uuid4()
        auth_user_id = uuid.uuid4()
        username = f"test_{uuid.uuid4().hex[:16]}"

        await admin_conn.execute(
            insert(User).values(
                id=user_id,
                auth_user_id=auth_user_id,
                account_status="active",
            )
        )

        await admin_conn.execute(
            insert(UserProfile).values(
                user_id=user_id,
                username=username,
                preferred_language="en",
            )
        )

        if role_names:
            for role_name in role_names:
                result = await admin_conn.execute(
                    select(Role.id).where(Role.name == role_name)
                )
                role_id = result.scalar_one_or_none()

                if role_id is None:
                    raise ValueError(f"Role does not exist: {role_name}")

                await admin_conn.execute(
                    insert(UserRole).values(
                        id=uuid.uuid4(),
                        user_id=user_id,
                        role_id=role_id,
                    )
                )

        await admin_conn.commit()

        user = TestUser(
            id=user_id,
            auth_user_id=auth_user_id,
            username=username,
        )
        created_users.append(user)
        return user

    yield factory

    for user in reversed(created_users):
        await purge_user(admin_conn, user.id)


@pytest_asyncio.fixture(scope="function")
async def api_client(app_engine):
    factory = async_sessionmaker(
        app_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def override_get_db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:

        async def as_user(user):
            app.dependency_overrides[get_current_user] = lambda: {
                "auth_user_id": str(user.auth_user_id),
                "email": None,
            }

        def as_anonymous():
            app.dependency_overrides.pop(get_current_user, None)

        client.as_user = as_user
        client.as_anonymous = as_anonymous

        try:
            yield client
        finally:
            app.dependency_overrides.pop(get_current_user, None)
            app.dependency_overrides.pop(get_db, None)

@pytest.fixture(scope="function")
def event_loop_policy():
    if sys.platform == "win32":
        import asyncio
        return asyncio.WindowsSelectorEventLoopPolicy()

    import asyncio
    return asyncio.DefaultEventLoopPolicy()
