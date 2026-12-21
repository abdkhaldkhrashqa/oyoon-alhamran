from sqlalchemy import exists, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.permission import Permission
from app.models.role_permission import RolePermission
from app.models.user_role import UserRole


DEFAULT_PERMISSIONS = [
    {"name": "courses.view", "description": "View courses"},
    {"name": "courses.create", "description": "Create courses"},
    {"name": "courses.update_own", "description": "Update own courses"},
    {"name": "courses.delete_own", "description": "Delete own courses"},
    {"name": "users.view", "description": "View users"},
    {"name": "users.manage", "description": "Manage user accounts"},
    {"name": "teachers.approve", "description": "Approve teachers"},
    {"name": "roles.view", "description": "View roles and permissions"},
    {"name": "roles.assign", "description": "Assign roles"},
    {"name": "roles.revoke", "description": "Revoke roles"},
    {
        "name": "platform.settings.manage",
        "description": "Manage platform settings",
    },
    {"name": "reports.view", "description": "View reports"},
]


async def seed_permissions(db: AsyncSession) -> None:
    statement = (
        insert(Permission)
        .values(DEFAULT_PERMISSIONS)
        .on_conflict_do_nothing(
            index_elements=[Permission.name]
        )
    )

    await db.execute(statement)


async def user_has_permission(
    db: AsyncSession,
    user_id,
    permission_name: str,
) -> bool:

    statement = (
        select(
            exists().where(
                UserRole.user_id == user_id,
                UserRole.revoked_at.is_(None),
                RolePermission.role_id == UserRole.role_id,
                RolePermission.permission_id == Permission.id,
                Permission.name == permission_name,
            )
        )
    )

    result = await db.execute(statement)

    return result.scalar_one()