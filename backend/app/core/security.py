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
        }

    except (jwt.PyJWTError, ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_active_user(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:

    try:
        auth_user_id = UUID(current_user["auth_user_id"])
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user identity",
        )

    user = await get_or_create_user(
        db=db,
        auth_user_id=auth_user_id,
    )

    if user.account_status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is not active.",
        )

    return {
        "id": str(user.id),
        "auth_user_id": str(user.auth_user_id),
        "email": current_user.get("email"),
        "account_status": user.account_status,
    }
def require_role(required_role: str):

    async def role_checker(
        current_user: dict = Depends(get_active_user),
        db: AsyncSession = Depends(get_db),
    ) -> dict:

        statement = (
            select(UserRole.id)
            .join(Role, UserRole.role_id == Role.id)
            .where(
                UserRole.user_id == UUID(current_user["id"]),
                Role.name == required_role,
                UserRole.revoked_at.is_(None),
            )
            .limit(1)
        )

        result = await db.execute(statement)

        if result.scalar_one_or_none() is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )

        return current_user

    return role_checker

def require_permission(required_permission: str):

    async def permission_checker(
        current_user: dict = Depends(get_active_user),
        db: AsyncSession = Depends(get_db),
    ) -> dict:

        has_permission = await user_has_permission(
            db=db,
            user_id=UUID(current_user["id"]),
            permission_name=required_permission,
        )

        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )

        return current_user

    return permission_checker