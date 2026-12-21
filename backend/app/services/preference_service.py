from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_preference import UserPreference


async def get_user_preferences(
    db: AsyncSession,
    user_id: UUID,
) -> dict[str, Any]:
    result = await db.execute(
        select(UserPreference).where(
            UserPreference.user_id == user_id
        )
    )

    record = result.scalar_one_or_none()

    if record is None:
        return {}

    return dict(record.preferences)


async def create_user_preferences(
    db: AsyncSession,
    user_id: UUID,
    preferences: dict[str, Any] | None = None,
) -> UserPreference:
    if preferences is not None and not isinstance(preferences, dict):
        raise ValueError("Preferences must be a dictionary.")

    record = UserPreference(
        user_id=user_id,
        preferences=preferences or {},
    )

    db.add(record)

    try:
        await db.commit()
        await db.refresh(record)
    except Exception:
        await db.rollback()
        raise

    return record


async def update_user_preferences(
    db: AsyncSession,
    user_id: UUID,
    updates: dict[str, Any],
) -> UserPreference:
    if not isinstance(updates, dict):
        raise ValueError("Preferences updates must be a dictionary.")

    result = await db.execute(
        select(UserPreference)
        .where(UserPreference.user_id == user_id)
        .with_for_update()
    )

    record = result.scalar_one_or_none()

    if record is None:
        record = UserPreference(
            user_id=user_id,
            preferences={},
        )
        db.add(record)

    current = dict(record.preferences or {})
    current.update(updates)

    record.preferences = current

    try:
        await db.commit()
        await db.refresh(record)
    except Exception:
        await db.rollback()
        raise

    return record