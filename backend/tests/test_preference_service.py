import pytest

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