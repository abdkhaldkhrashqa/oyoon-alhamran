from sqlalchemy import exists, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.permission import Permission
from app.models.role import Role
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
    {"name": "teaching.answer", "description": "Submit teacher answers"},
    {"name": "teaching.review", "description": "Review teacher answers"},
    {"name": "points.adjust", "description": "Adjust user points"},
    {"name": "billing.manage", "description": "Manage plans and subscriptions"},
    {"name": "files.manage", "description": "Access and delete any private file"},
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

    role_result = await db.execute(select(Role.id, Role.name))
    roles = {name: role_id for role_id, name in role_result.all()}

    permission_result = await db.execute(
        select(Permission.id, Permission.name).where(
            Permission.name.in_([
                "teaching.answer",
                "teaching.review",
                "points.adjust",
                "billing.manage",
                "files.manage",
            ])
        )
    )
    permissions = {
        name: permission_id
        for permission_id, name in permission_result.all()
    }

    role_permission_map = {
        "teacher": ["teaching.answer"],
        "admin": [
            "teaching.answer",
            "teaching.review",
            "points.adjust",
            "billing.manage",
        ],
        "owner": [
            "teaching.answer",
            "teaching.review",
            "points.adjust",
            "billing.manage",
            "files.manage",
        ],
    }

    mappings = [
        {
            "role_id": roles[role_name],
            "permission_id": permissions[permission_name],
        }
        for role_name, permission_names in role_permission_map.items()
        if role_name in roles
        for permission_name in permission_names
        if permission_name in permissions
    ]

    if mappings:
        mapping_statement = (
            insert(RolePermission)
            .values(mappings)
            .on_conflict_do_nothing(
                index_elements=[
                    RolePermission.role_id,
                    RolePermission.permission_id,
                ]
            )
        )
        await db.execute(mapping_statement)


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