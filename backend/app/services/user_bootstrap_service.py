from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.student_profile import StudentProfile
from app.models.role import Role
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.user_role import UserRole


async def bootstrap_user_account(
    db: AsyncSession,
    user_id: UUID,
    display_name: str | None = None,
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
        select(UserProfile).where(
            UserProfile.user_id == user_id
        )
    )
    profile = profile_result.scalar_one_or_none()

    if profile is None:
        db.add(
            UserProfile(
                user_id=user_id,
                username=f"u_{user_id.hex[:28]}",
                preferred_language="en",
                display_name=display_name,
            )
        )
    elif not profile.display_name and display_name:
        profile.display_name = display_name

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
       # Ensure student profile exists for active student accounts.
    student_role_result = await db.execute(
        select(UserRole.id)
        .join(Role, Role.id == UserRole.role_id)
        .where(
            UserRole.user_id == user_id,
            UserRole.revoked_at.is_(None),
            Role.name == "student",
        )
        .limit(1)
    )

    has_student_role = student_role_result.scalar_one_or_none()

    if has_student_role is not None:
        student_profile_result = await db.execute(
            select(StudentProfile.id).where(
                StudentProfile.user_id == user_id
            )
        )

        if student_profile_result.scalar_one_or_none() is None:
            db.add(
                StudentProfile(
                    user_id=user_id,
                )
            )


    await db.commit()




