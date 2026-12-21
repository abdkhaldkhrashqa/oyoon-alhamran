import asyncio
import uuid

import pytest
from sqlalchemy import delete, func, insert, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.models.teacher_application import TeacherApplication
from app.models.teacher_application_history import TeacherApplicationHistory
from app.models.user import User
from app.services.user_service import get_or_create_user
import app.services.teacher_application_service as teacher_service

from tests.helpers.cleanup import purge_user


async def unlocked_get_active_user(db, user_id, lock=False):
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if user is None or user.account_status != "active":
        raise AssertionError("Expected an existing active user")

    return user


@pytest.mark.asyncio
async def test_get_or_create_user_commits_and_is_visible_to_another_connection(
    db_session,
    admin_conn,
):
    """Characterization: Creating a user commits it and makes it visible to another connection."""
    auth_user_id = uuid.uuid4()

    try:
        user = await get_or_create_user(db_session, auth_user_id)

        result = await admin_conn.execute(
            select(User.id).where(User.auth_user_id == auth_user_id)
        )

        assert result.scalar_one() == user.id

    finally:
        result = await admin_conn.execute(
            select(User.id).where(User.auth_user_id == auth_user_id)
        )
        user_id = result.scalar_one_or_none()

        if user_id is not None:
            await purge_user(admin_conn, user_id)


@pytest.mark.asyncio
async def test_concurrent_get_or_create_user_creates_exactly_one_row(
    app_engine,
    admin_conn,
):
    """Characterization: Concurrent first-time calls for one auth ID result in exactly one user."""
    auth_user_id = uuid.uuid4()

    factory = async_sessionmaker(
        app_engine,
        expire_on_commit=False,
    )

    async def create_user():
        async with factory() as session:
            return await get_or_create_user(session, auth_user_id)

    try:
        first, second = await asyncio.gather(
            create_user(),
            create_user(),
        )

        assert first.id == second.id

        result = await admin_conn.execute(
            select(func.count())
            .select_from(User)
            .where(User.auth_user_id == auth_user_id)
        )

        assert result.scalar_one() == 1

    finally:
        result = await admin_conn.execute(
            select(User.id).where(User.auth_user_id == auth_user_id)
        )
        user_id = result.scalar_one_or_none()

        if user_id is not None:
            await purge_user(admin_conn, user_id)


@pytest.mark.asyncio
async def test_atomic_create_teacher_application_persists_on_success(
    db_session,
    admin_conn,
    make_user,
    monkeypatch,
):
    """Characterization: Successful teacher application creation commits the application and history."""
    monkeypatch.setattr(
        teacher_service,
        "_get_active_user",
        unlocked_get_active_user,
    )

    user = await make_user()

    application = await teacher_service.create_teacher_application(
        db_session,
        user.id,
    )

    result = await admin_conn.execute(
        select(TeacherApplication.status).where(
            TeacherApplication.id == application.id
        )
    )

    assert result.scalar_one() == "draft"

    history_result = await admin_conn.execute(
        select(
            TeacherApplicationHistory.old_status,
            TeacherApplicationHistory.new_status,
        ).where(
            TeacherApplicationHistory.application_id == application.id
        )
    )

    history = history_result.one()

    assert history.old_status is None
    assert history.new_status == "draft"

@pytest.mark.asyncio
async def test_atomic_rolls_back_all_writes_after_failure(
    db_session,
    admin_conn,
    make_user,
    monkeypatch,
):
    """Characterization: An exception after the first application write rolls back the transaction."""
    monkeypatch.setattr(
        teacher_service,
        "_get_active_user",
        unlocked_get_active_user,
    )

    user = await make_user()

    async def fail_after_first_write(*args, **kwargs):
        raise RuntimeError("Forced characterization failure")

    monkeypatch.setattr(
        teacher_service,
        "_add_history",
        fail_after_first_write,
    )

    with pytest.raises(
        RuntimeError,
        match="Forced characterization failure",
    ):
        await teacher_service.create_teacher_application(
            db_session,
            user.id,
        )

    application_result = await admin_conn.execute(
        select(func.count())
        .select_from(TeacherApplication)
        .where(TeacherApplication.user_id == user.id)
    )

    history_result = await admin_conn.execute(
        select(func.count())
        .select_from(TeacherApplicationHistory)
        .where(TeacherApplicationHistory.actor_user_id == user.id)
    )

    assert application_result.scalar_one() == 0
    assert history_result.scalar_one() == 0


@pytest.mark.asyncio
async def test_atomic_commits_when_session_already_has_autobegun_transaction(
    db_session,
    admin_conn,
    make_user,
):
    """Characterization: _atomic commits a transaction that was already autobegun by the session."""
    user = await make_user()

    await db_session.execute(
        select(User.id).where(User.id == user.id)
    )

    assert db_session.in_transaction()

    application = TeacherApplication(
        user_id=user.id,
        status="draft",
    )

    async with teacher_service._atomic(db_session):
        db_session.add(application)

    assert not db_session.in_transaction()

    result = await admin_conn.execute(
        select(TeacherApplication.id).where(
            TeacherApplication.id == application.id
        )
    )

    assert result.scalar_one() == application.id


@pytest.mark.asyncio
async def test_approval_with_app_role_succeeds_with_current_grants(
    db_session,
    admin_conn,
    make_user,
    monkeypatch,
):
    """Characterization: Approval succeeds with current app-role grants."""

    monkeypatch.setattr(
        teacher_service,
        "_get_active_user",
        unlocked_get_active_user,
    )

    actor = await make_user(role_names=["admin"])
    applicant = await make_user()

    application_id = uuid.uuid4()

    await admin_conn.execute(
        insert(TeacherApplication).values(
            id=application_id,
            user_id=applicant.id,
            status="under_review",
        )
    )
    await admin_conn.commit()

    try:
        await teacher_service.approve_teacher_application(
            db_session,
            application_id,
            actor.id,
            "Characterization approval",
        )

        result = await admin_conn.execute(
            select(TeacherApplication.status).where(
                TeacherApplication.id == application_id
            )
        )

        assert result.scalar_one() == "approved"

    finally:
        await admin_conn.rollback()

        await admin_conn.execute(
            delete(TeacherApplicationHistory).where(
                TeacherApplicationHistory.application_id == application_id
            )
        )

        await admin_conn.execute(
            delete(TeacherApplication).where(
                TeacherApplication.id == application_id
            )
        )

        await admin_conn.commit()
