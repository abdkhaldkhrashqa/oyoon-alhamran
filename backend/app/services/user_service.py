from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy.exc import IntegrityError

from app.models import User


async def get_or_create_user(
    db: AsyncSession,
    auth_user_id: UUID,
) -> User:
    """
    Retrieve an existing internal user or create one
    using a verified Supabase Auth user ID.
    """

    result = await db.execute(
        select(User).where(
            User.auth_user_id == auth_user_id
        )
    )

    user = result.scalar_one_or_none()

    if user is not None:
        return user

    user = User(
        auth_user_id=auth_user_id,
        account_status="active",
    )

    db.add(user)

    try:
        await db.commit()
        await db.refresh(user)

    except IntegrityError:
        await db.rollback()

        # Another request may have created the same user.
        result = await db.execute(
            select(User).where(
                User.auth_user_id == auth_user_id
            )
        )

        user = result.scalar_one_or_none()

        if user is None:
            raise

    return user