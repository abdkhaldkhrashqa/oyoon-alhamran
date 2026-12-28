import re

from sqlalchemy import text


_CLEANUP_TABLES: list[tuple[str, str]] = []

_IDENTIFIER = re.compile(r"^[a-z_][a-z0-9_]*$")


def register_cleanup(table: str, user_column: str) -> None:
    if "." not in table:
        raise ValueError("Table must be schema-qualified")

    schema, table_name = table.split(".", 1)

    if not all(
        _IDENTIFIER.fullmatch(value)
        for value in (schema, table_name, user_column)
    ):
        raise ValueError("Invalid SQL identifier")

    entry = (table, user_column)
    if entry not in _CLEANUP_TABLES:
        _CLEANUP_TABLES.append(entry)


# Register parent tables before dependent tables.
register_cleanup("billing.subscriptions", "user_id")
register_cleanup("ai.ai_requests", "user_id")
register_cleanup("files.private_files", "owner_user_id")
register_cleanup("files.private_file_events", "actor_user_id")
register_cleanup("identity.user_roles", "user_id")
register_cleanup("identity.user_roles", "assigned_by_user_id")
register_cleanup("identity.user_roles", "revoked_by_user_id")
register_cleanup("identity.teacher_applications", "user_id")
register_cleanup("identity.teacher_applications", "reviewed_by_user_id")
register_cleanup("identity.teacher_application_history", "actor_user_id")
register_cleanup("identity.teacher_profiles", "user_id")
register_cleanup("identity.account_deletion_requests", "user_id")
register_cleanup("identity.account_status_history", "user_id")
register_cleanup("identity.account_status_history", "actor_user_id")
register_cleanup("identity.user_consents", "user_id")
register_cleanup("identity.user_preferences", "user_id")
register_cleanup("identity.user_profiles", "user_id")
register_cleanup("identity.username_history", "user_id")


async def purge_user(admin_conn, user_id) -> None:
    await admin_conn.execute(
        text(
            """
            DELETE FROM "identity"."teacher_application_history"
            WHERE "application_id" IN (
                SELECT "id"
                FROM "identity"."teacher_applications"
                WHERE "user_id" = :user_id
                   OR "reviewed_by_user_id" = :user_id
            )
            """
        ),
        {"user_id": user_id},
    )

    for qualified_table, user_column in reversed(_CLEANUP_TABLES):
        schema, table_name = qualified_table.split(".", 1)

        statement = text(
            f'DELETE FROM "{schema}"."{table_name}" '
            f'WHERE "{user_column}" = :user_id'
        )
        await admin_conn.execute(statement, {"user_id": user_id})

    await admin_conn.execute(
        text('DELETE FROM "identity"."users" WHERE "id" = :user_id'),
        {"user_id": user_id},
    )


    await admin_conn.commit()
