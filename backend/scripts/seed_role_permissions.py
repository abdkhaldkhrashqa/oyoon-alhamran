import asyncio
import os
import selectors
import sys
from pathlib import Path
import argparse
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env", override=False)

EXPECTED_DATABASE = "oyoon_alhamran_test"
EXPECTED_USER = "oyoon_migrator"

ROLE_PERMISSIONS = {
    "student": [
        "courses.view",
    ],
    "teacher": [
        "courses.view",
        "courses.create",
        "courses.update_own",
        "courses.delete_own",
        "reports.view",
    ],
    "admin": [
        "courses.view",
        "courses.create",
        "courses.update_own",
        "courses.delete_own",
        "reports.view",
        "users.view",
        "users.manage",
        "teachers.approve",
        "roles.view",
    ],
    "owner": [
        "courses.view",
        "courses.create",
        "courses.update_own",
        "courses.delete_own",
        "reports.view",
        "users.view",
        "users.manage",
        "teachers.approve",
        "roles.view",
        "roles.assign",
        "roles.revoke",
        "platform.settings.manage",
    ],
}


def get_database_url() -> str:
    database_url = os.getenv("MIGRATION_DATABASE_URL")

    if not database_url:
        raise RuntimeError("MIGRATION_DATABASE_URL is missing")

    parsed_url = make_url(database_url)

    if parsed_url.database != EXPECTED_DATABASE:
        raise RuntimeError("Database is not approved for seeding")

    if parsed_url.username != EXPECTED_USER:
        raise RuntimeError("Database user is not approved for seeding")

    return parsed_url.set(
        drivername="postgresql+asyncpg"
    ).render_as_string(hide_password=False)


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply missing role-permission mappings",
    )
    args = parser.parse_args()

    database_url = get_database_url()

    engine = create_async_engine(
        database_url,
        pool_pre_ping=True,
    )
    

    SessionLocal = async_sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    try:
        async with SessionLocal.begin() as session:
            result = await session.execute(
                text("""
                    SELECT
                        current_database(),
                        current_user,
                        has_table_privilege(
                            current_user,
                            'identity.role_permissions',
                            'INSERT'
                        ),
                        has_table_privilege(
                            current_user,
                            'identity.role_permissions',
                            'SELECT'
                        )
                """)
            )

            database, user, can_insert, can_select = result.one()

            if database != EXPECTED_DATABASE:
                raise RuntimeError(
                    "Connected database is not approved"
                )

            if user != EXPECTED_USER:
                raise RuntimeError(
                    "Connected user is not approved"
                )

            if not can_insert or not can_select:
                raise RuntimeError(
                    "Required role_permissions privileges are missing"
                )

            roles_result = await session.execute(
                text("SELECT name FROM identity.roles")
            )
            existing_roles = set(roles_result.scalars().all())

            permissions_result = await session.execute(
                text("SELECT name FROM identity.permissions")
            )
            existing_permissions = set(
                permissions_result.scalars().all()
            )

            required_roles = set(ROLE_PERMISSIONS)

            required_permissions = {
                permission
                for permissions in ROLE_PERMISSIONS.values()
                for permission in permissions
            }

            missing_roles = required_roles - existing_roles
            missing_permissions = (
                required_permissions - existing_permissions
            )

            if missing_roles:
                raise RuntimeError(
                    f"Missing roles: {sorted(missing_roles)}"
                )

            if missing_permissions:
                raise RuntimeError(
                    "Missing permissions: "
                    f"{sorted(missing_permissions)}"
                )
            existing_mapping_result = await session.execute(
                text("""
                    SELECT r.name, p.name
                    FROM identity.role_permissions rp
                    JOIN identity.roles r ON r.id = rp.role_id
                    JOIN identity.permissions p ON p.id = rp.permission_id
                """)
            )

            existing_pairs = set(existing_mapping_result.all())

            expected_pairs = {
                (role_name, permission_name)
                for role_name, permissions in ROLE_PERMISSIONS.items()
                for permission_name in permissions
            }

            unexpected_pairs = existing_pairs - expected_pairs
            missing_pairs = expected_pairs - existing_pairs

            if unexpected_pairs:
                raise RuntimeError(
                    f"Unexpected existing mappings: {sorted(unexpected_pairs)}"
                )

            if not args.apply:
                print("DRY RUN: No database changes were made.")
                print(f"Expected mappings: {len(expected_pairs)}")
                print(f"Already existing: {len(existing_pairs)}")
                print(f"Missing mappings: {len(missing_pairs)}")
                return
            values = []
            parameters = {}

            index = 0

            for role_name, permissions in ROLE_PERMISSIONS.items():
                for permission_name in permissions:
                    values.append(
                        f"(:role_{index}, :permission_{index})"
                    )
                    parameters[f"role_{index}"] = role_name
                    parameters[f"permission_{index}"] = permission_name
                    index += 1

            statement = text(f"""
                INSERT INTO identity.role_permissions (
                    role_id,
                    permission_id
                )
                SELECT
                    r.id,
                    p.id
                FROM (VALUES {", ".join(values)})
                    AS desired(role_name, permission_name)
                JOIN identity.roles r
                    ON r.name = desired.role_name
                JOIN identity.permissions p
                    ON p.name = desired.permission_name
                ON CONFLICT (role_id, permission_id)
                DO NOTHING
                RETURNING role_id, permission_id
            """)

            inserted = await session.execute(
                statement,
                parameters,
            )

            inserted_count = len(inserted.all())

            total_result = await session.execute(
                text("""
                    SELECT COUNT(*)
                    FROM identity.role_permissions
                """)
            )

            total_links = total_result.scalar_one()

        print("Role permissions seeded successfully.")
        print(f"New links added: {inserted_count}")
        print(f"Already existing: {index - inserted_count}")
        print(f"Total role-permission links: {total_links}")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    loop_factory = lambda: asyncio.SelectorEventLoop(
        selectors.SelectSelector()
    )

    asyncio.run(main(), loop_factory=loop_factory)