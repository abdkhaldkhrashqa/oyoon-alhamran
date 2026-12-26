import os
import uuid
import asyncio
import sys

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, delete, insert, select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.models import User, UserRole
from app.models.role import Role
from app.services.permission_service import user_has_permission
from dotenv import load_dotenv

load_dotenv()


TEST_DATABASE = "oyoon_alhamran_test"


def validate_database_url(variable_name: str, expected_user: str):
    value = os.environ.get(variable_name)

    if not value:
        raise RuntimeError(
            f"Required environment variable {variable_name} is missing."
        )

    url = make_url(value)

    if url.database != TEST_DATABASE:
        raise RuntimeError(
            f"{variable_name} must point to {TEST_DATABASE}."
        )

    if url.username != expected_user:
        raise RuntimeError(
            f"{variable_name} must use database user {expected_user}."
        )

    return url


@pytest.fixture
def test_users():
    test_url = validate_database_url(
        "MIGRATION_DATABASE_URL",
        "oyoon_migrator",
    )

    setup_engine = create_engine(test_url)

    user_ids = {
        name: uuid.uuid4()
        for name in (
            "student",
            "teacher",
            "admin",
            "owner",
            "no_role",
            "revoked",
            "dual_role",
        )
    }

    try:
        with setup_engine.connect() as conn:
            database_name, database_user = conn.exec_driver_sql(
                "SELECT current_database(), current_user"
            ).one()

            assert database_name == TEST_DATABASE
            assert database_user == "oyoon_migrator"

        with setup_engine.begin() as conn:
            role_ids = dict(
                conn.execute(
                    select(Role.name, Role.id)
                ).all()
            )

            expected_roles = {"student", "teacher", "admin", "owner"}

            if not expected_roles.issubset(role_ids):
                raise RuntimeError("Required RBAC roles are missing.")

            conn.execute(
                insert(User),
                [
                    {
                        "id": user_id,
                        "auth_user_id": uuid.uuid4(),
                        "account_status": "active",
                    }
                    for user_id in user_ids.values()
                ],
            )

            assignments = [
                ("student", "student", None),
                ("teacher", "teacher", None),
                ("admin", "admin", None),
                ("owner", "owner", None),
                ("revoked", "student", datetime.now(timezone.utc)),
                ("dual_role", "student", None),
                ("dual_role", "teacher", None),
            ]

            conn.execute(
                insert(UserRole),
                [
                    {
                        "user_id": user_ids[user_name],
                        "role_id": role_ids[role_name],
                        "revoked_at": revoked_at,
                    }
                    for user_name, role_name, revoked_at in assignments
                ],
            )

        yield user_ids

    finally:
        try:
            with setup_engine.begin() as conn:
                conn.execute(
                    delete(UserRole).where(
                        UserRole.user_id.in_(list(user_ids.values()))
                    )
                )

                conn.execute(
                    delete(User).where(
                        User.id.in_(list(user_ids.values()))
                    )
                )
        finally:
            setup_engine.dispose()
def test_user_has_permission_integration(test_users):

    async def run_test():
        app_url = validate_database_url(
            "TEST_DATABASE_URL",
            "oyoon_app",
        )

        engine = create_async_engine(
            app_url,
            pool_pre_ping=True,
        )

        session_factory = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

        try:
            async with session_factory() as db:

                # Existing permission tests
                assert await user_has_permission(
                    db, test_users["student"], "courses.view"
                ) is True

                assert await user_has_permission(
                    db, test_users["student"], "courses.create"
                ) is False

                assert await user_has_permission(
                    db, test_users["teacher"], "courses.create"
                ) is True

                assert await user_has_permission(
                    db, test_users["admin"], "users.manage"
                ) is True

                assert await user_has_permission(
                    db, test_users["owner"], "platform.settings.manage"
                ) is True

                assert await user_has_permission(
                    db, test_users["no_role"], "courses.view"
                ) is False

                assert await user_has_permission(
                    db, test_users["revoked"], "courses.view"
                ) is False

                assert await user_has_permission(
                    db, test_users["dual_role"], "courses.view"
                ) is True

                assert await user_has_permission(
                    db, test_users["dual_role"], "courses.create"
                ) is True

                # P12: Teacher permissions
                assert await user_has_permission(
                    db, test_users["teacher"], "teaching.answer"
                ) is True

                assert await user_has_permission(
                    db, test_users["teacher"], "teaching.review"
                ) is False

                assert await user_has_permission(
                    db, test_users["teacher"], "points.adjust"
                ) is False

                # P12: Admin and owner permissions
                for role_name in ("admin", "owner"):
                    for permission in (
                        "teaching.answer",
                        "teaching.review",
                        "points.adjust",
                    ):
                        assert await user_has_permission(
                            db, test_users[role_name], permission
                        ) is True

                # P12: Student permissions
                for permission in (
                    "teaching.answer",
                    "teaching.review",
                    "points.adjust",
                ):
                    assert await user_has_permission(
                        db, test_users["student"], permission
                    ) is False
                # P13: Billing management permissions
                for role_name in ("admin", "owner"):
                    assert await user_has_permission(
                        db, test_users[role_name], "billing.manage",
                    ) is True

                for role_name in ("student", "teacher", "no_role"):
                    assert await user_has_permission(
                        db, test_users[role_name], "billing.manage",
                    ) is False
        finally:
            await engine.dispose()

    if sys.platform == "win32":
        loop = asyncio.SelectorEventLoop()
        try:
            asyncio.set_event_loop(loop)
            loop.run_until_complete(run_test())
        finally:
            loop.close()
            asyncio.set_event_loop(None)
    else:
        asyncio.run(run_test())