import jwt

from uuid import UUID

from app.services.permission_service import user_has_permission

from sqlalchemy import select
from app.models.role import Role
from app.models.user_role import UserRole

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.jwt import verify_access_token
from app.db.session import get_db
from app.services.user_service import get_or_create_user
from app.services.user_bootstrap_service import bootstrap_user_account


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        claims = verify_access_token(credentials.credentials)

        user_id = claims.get("sub")

        if not isinstance(user_id, str) or not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid user identity",
            )

        return {
            "auth_user_id": user_id,
            "email": claims.get("email"),
            "display_name": (claims.get("user_metadata") or {}).get("display_name"),
        }

    except (jwt.PyJWTError, ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_authenticated_user(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Resolve the authenticated identity to a local application user."""
    try:
        auth_user_id = UUID(current_user["auth_user_id"])
    except (ValueError, TypeError, KeyError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user identity",
        )

    user = await get_or_create_user(
        db=db,
        auth_user_id=auth_user_id,
    )

    return {
        "id": str(user.id),
        "email": current_user.get("email"),
        "account_status": user.account_status,
        "display_name": current_user.get("display_name"),
    }


async def get_active_user(
    current_user: dict = Depends(get_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user["account_status"] != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is not active.",
        )

    await bootstrap_user_account(
        db,
        UUID(current_user["id"]),
        current_user.get("display_name"),
    )

    return current_user


async def _check_user_role(
    db: AsyncSession,
    user_id: UUID,
    role_name: str,
) -> bool:
    result = await db.execute(
        select(UserRole.id)
        .join(Role, UserRole.role_id == Role.id)
        .where(
            UserRole.user_id == user_id,
            Role.name == role_name,
            UserRole.revoked_at.is_(None),
        )
    )
    return result.scalar_one_or_none() is not None


def require_role(role_name: str):
    async def role_checker(
        current_user: dict = Depends(get_active_user),
        db: AsyncSession = Depends(get_db),
    ) -> dict:
        user_id = UUID(current_user["id"])

        if not await _check_user_role(db, user_id, role_name):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )

        return current_user

    return role_checker


def require_permission(permission_name: str):
    async def permission_checker(
        current_user: dict = Depends(get_active_user),
        db: AsyncSession = Depends(get_db),
    ) -> dict:
        user_id = UUID(current_user["id"])

        allowed = await user_has_permission(
            db=db,
            user_id=user_id,
            permission_name=permission_name,
        )

        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have the required permission.",
            )

        return current_user

    return permission_checker




