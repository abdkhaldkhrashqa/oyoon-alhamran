import re
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user_profile import UserProfile
from app.models.username_history import UsernameHistory


USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,30}$")

PROFILE_UPDATE_FIELDS = {
    "display_name",
    "preferred_language",
    "timezone",
    "avatar_key",
}


def validate_username(username: str) -> None:
    if not USERNAME_PATTERN.fullmatch(username):
        raise ValueError(
            "Username must contain 3-30 letters, numbers, or underscores."
        )


async def get_user_profile(
    db: AsyncSession,
    user_id: UUID,
) -> UserProfile | None:
    result = await db.execute(
        select(UserProfile).where(UserProfile.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def create_user_profile(
    db: AsyncSession,
    user_id: UUID,
    username: str,
    preferred_language: str = "en",
    display_name: str | None = None,
    timezone: str | None = None,
    avatar_key: str | None = None,
) -> UserProfile:
    validate_username(username)

    profile = UserProfile(
        user_id=user_id,
        username=username,
        preferred_language=preferred_language,
        display_name=display_name,
        timezone=timezone,
        avatar_key=avatar_key,
    )

    db.add(profile)

    try:
        await db.commit()
        await db.refresh(profile)
    except IntegrityError as exc:
        await db.rollback()
        raise ValueError(
            "Profile already exists or username is already taken."
        ) from exc

    return profile


async def update_user_profile(
    db: AsyncSession,
    user_id: UUID,
    **updates,
) -> UserProfile:
    invalid_fields = set(updates) - PROFILE_UPDATE_FIELDS

    if invalid_fields:
        raise ValueError(
            f"Unsupported profile fields: {', '.join(sorted(invalid_fields))}"
        )

    profile = await get_user_profile(db, user_id)

    if profile is None:
        raise ValueError("User profile not found.")

    for field, value in updates.items():
        setattr(profile, field, value)

    try:
        await db.commit()
        await db.refresh(profile)
    except IntegrityError as exc:
        await db.rollback()
        raise ValueError("Profile update failed.") from exc

    return profile


async def change_username(
    db: AsyncSession,
    user_id: UUID,
    new_username: str,
) -> UserProfile:
    validate_username(new_username)

    result = await db.execute(
        select(UserProfile)
        .where(UserProfile.user_id == user_id)
        .with_for_update()
    )
    profile = result.scalar_one_or_none()

    if profile is None:
        raise ValueError("User profile not found.")

    if profile.username.casefold() == new_username.casefold():
        await db.commit()
        await db.refresh(profile)
        return profile

    old_username = profile.username
    profile.username = new_username

    history = UsernameHistory(
        user_id=user_id,
        old_username=old_username,
        new_username=new_username,
    )
    db.add(history)

    try:
        await db.commit()
        await db.refresh(profile)
    except IntegrityError as exc:
        await db.rollback()
        raise ValueError("Username is already taken.") from exc

    return profile