from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.role import Role
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.user_role import UserRole


async def bootstrap_user_account(
    db: AsyncSession,
    user_id: UUID,
) -> None:
    """Ensure an active user has a profile and an initial student role."""

    user_result = await db.execute(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
    )
    user = user_result.scalar_one_or_none()

    if user is None:
        raise ValueError("User does not exist.")

    if user.account_status != "active":
        return

    profile_result = await db.execute(
        select(UserProfile.user_id).where(
            UserProfile.user_id == user_id
        )
    )

    if profile_result.scalar_one_or_none() is None:
        db.add(
            UserProfile(
                user_id=user_id,
                username=f"u_{user_id.hex[:28]}",
                preferred_language="en",
            )
        )

    role_result = await db.execute(
        select(UserRole.id)
        .where(
            UserRole.user_id == user_id,
            UserRole.revoked_at.is_(None),
        )
        .limit(1)
    )

    if role_result.scalar_one_or_none() is None:
        student_result = await db.execute(
            select(Role.id).where(Role.name == "student")
        )
        student_role_id = student_result.scalar_one_or_none()

        if student_role_id is None:
            raise RuntimeError(
                "The student role is missing from the database."
            )

        db.add(
            UserRole(
                user_id=user_id,
                role_id=student_role_id,
            )
        )

    await db.commit()
