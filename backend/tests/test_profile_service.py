import pytest
from sqlalchemy import delete, select

from app.models.user_profile import UserProfile
from app.models.username_history import UsernameHistory
from app.services.profile_service import (
    change_username,
    create_user_profile,
    get_user_profile,
    update_user_profile,
)


@pytest.mark.asyncio
async def test_create_user_profile_defaults_to_english(
    db_session, make_user, admin_conn
):
    user = await make_user()

    await admin_conn.execute(
        delete(UserProfile).where(UserProfile.user_id == user.id)
    )
    await admin_conn.commit()

    profile = await create_user_profile(
        db_session,
        user.id,
        "profile_test_001",
    )

    assert profile.user_id == user.id
    assert profile.username == "profile_test_001"
    assert profile.preferred_language == "en"


@pytest.mark.asyncio
async def test_get_user_profile(db_session, make_user):
    user = await make_user()

    profile = await get_user_profile(db_session, user.id)

    assert profile is not None
    assert profile.user_id == user.id
    assert profile.username == user.username


@pytest.mark.asyncio
async def test_update_user_profile(db_session, make_user):
    user = await make_user()

    profile = await update_user_profile(
        db_session,
        user.id,
        display_name="Test Display",
        preferred_language="ar",
    )

    assert profile.display_name == "Test Display"
    assert profile.preferred_language == "ar"


@pytest.mark.asyncio
async def test_update_rejects_username_field(db_session, make_user):
    user = await make_user()

    with pytest.raises(ValueError, match="Unsupported profile fields"):
        await update_user_profile(
            db_session,
            user.id,
            username="new_username",
        )


@pytest.mark.asyncio
async def test_change_username_records_history(
    db_session, make_user
):
    user = await make_user()

    old_username = user.username
    new_username = "changed_username"

    profile = await change_username(
        db_session,
        user.id,
        new_username,
    )

    assert profile.username == new_username

    result = await db_session.execute(
        select(UsernameHistory).where(
            UsernameHistory.user_id == user.id
        )
    )
    history = result.scalar_one()

    assert history.old_username == old_username
    assert history.new_username == new_username


@pytest.mark.asyncio
async def test_change_username_rejects_duplicate(
    db_session, make_user
):
    first_user = await make_user()
    second_user = await make_user()

    with pytest.raises(ValueError, match="Username is already taken"):
        await change_username(
            db_session,
            first_user.id,
            second_user.username,
        )


@pytest.mark.asyncio
async def test_create_profile_rejects_invalid_username(
    db_session, make_user, admin_conn
):
    user = await make_user()

    await admin_conn.execute(
        delete(UserProfile).where(UserProfile.user_id == user.id)
    )
    await admin_conn.commit()

    with pytest.raises(ValueError, match="Username must contain"):
        await create_user_profile(
            db_session,
            user.id,
            "ab",
        )
@pytest.mark.asyncio
async def test_change_username_case_only_is_noop(
    db_session,
    make_user,
):
    user = await make_user()
    original_username = user.username

    profile = await change_username(
        db_session,
        user.id,
        original_username.swapcase(),
    )

    assert profile.username == original_username

    result = await db_session.execute(
        select(UsernameHistory).where(
            UsernameHistory.user_id == user.id
        )
    )
    assert result.scalars().all() == []
