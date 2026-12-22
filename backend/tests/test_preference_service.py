import pytest
import asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.services.preference_service import (
    get_user_preferences,
    create_user_preferences,
    update_user_preferences,
)


@pytest.mark.asyncio
async def test_get_missing_preferences(db_session, make_user):
    user = await make_user()

    preferences = await get_user_preferences(
        db_session,
        user.id,
    )

    assert preferences == {}


@pytest.mark.asyncio
async def test_create_user_preferences(db_session, make_user):
    user = await make_user()

    record = await create_user_preferences(
        db_session,
        user.id,
        {"notifications": True, "theme": "dark"},
    )

    assert record.preferences["notifications"] is True
    assert record.preferences["theme"] == "dark"


@pytest.mark.asyncio
async def test_update_user_preferences(db_session, make_user):
    user = await make_user()

    await create_user_preferences(
        db_session,
        user.id,
        {"theme": "dark", "notifications": True},
    )

    record = await update_user_preferences(
        db_session,
        user.id,
        {"theme": "light"},
    )

    assert record.preferences["theme"] == "light"
    assert record.preferences["notifications"] is True


@pytest.mark.asyncio
async def test_update_creates_missing_preferences(db_session, make_user):
    user = await make_user()

    record = await update_user_preferences(
        db_session,
        user.id,
        {"theme": "dark"},
    )

    assert record.preferences == {"theme": "dark"}


@pytest.mark.asyncio
async def test_create_rejects_non_dictionary(db_session, make_user):
    user = await make_user()

    with pytest.raises(ValueError, match="dictionary"):
        await create_user_preferences(
            db_session,
            user.id,
            ["dark"],
        )


@pytest.mark.asyncio
async def test_update_rejects_non_dictionary(db_session, make_user):
    user = await make_user()

    with pytest.raises(ValueError, match="dictionary"):
        await update_user_preferences(
            db_session,
            user.id,
            ["dark"],
        )
@pytest.mark.asyncio
async def test_concurrent_updates_create_missing_preferences(
    app_engine,
    make_user,
):
    user = await make_user()

    session_factory = async_sessionmaker(
        app_engine,
        expire_on_commit=False,
    )

    async def update_preferences(updates):
        async with session_factory() as session:
            return await update_user_preferences(
                session,
                user.id,
                updates,
            )

    await asyncio.gather(
        update_preferences({"theme": "dark"}),
        update_preferences({"notifications": True}),
    )

    async with session_factory() as session:
        preferences = await get_user_preferences(session, user.id)

    assert preferences == {
        "theme": "dark",
        "notifications": True,
    }
@pytest.mark.asyncio
async def test_concurrent_updates_preserve_existing_preferences(
    app_engine,
    make_user,
):
    user = await make_user()

    session_factory = async_sessionmaker(
        app_engine,
        expire_on_commit=False,
    )

    async with session_factory() as session:
        await create_user_preferences(
            session,
            user.id,
            {"theme": "dark", "language": "en"},
        )

    async def update_preferences(updates):
        async with session_factory() as session:
            await update_user_preferences(
                session,
                user.id,
                updates,
            )

    await asyncio.gather(
        update_preferences({"theme": "light"}),
        update_preferences({"notifications": True}),
    )

    async with session_factory() as session:
        preferences = await get_user_preferences(session, user.id)

    assert preferences == {
        "theme": "light",
        "language": "en",
        "notifications": True,
    }
