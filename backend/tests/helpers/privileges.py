from sqlalchemy import text


TABLE_PRIVILEGES = {
    "SELECT",
    "INSERT",
    "UPDATE",
    "DELETE",
    "TRUNCATE",
    "REFERENCES",
    "TRIGGER",
}

SCHEMA_PRIVILEGES = {"USAGE", "CREATE"}


async def assert_table_privileges(
    conn,
    role: str,
    qualified_table: str,
    expected: set[str],
) -> None:
    unknown = expected - TABLE_PRIVILEGES
    if unknown:
        raise ValueError(f"Unsupported table privileges: {sorted(unknown)}")

    result = await conn.execute(
        text("""
            SELECT privilege
            FROM unnest(CAST(:privileges AS text[])) AS privilege
            WHERE has_table_privilege(:role, :table_name, privilege)
        """),
        {
            "role": role,
            "table_name": qualified_table,
            "privileges": sorted(TABLE_PRIVILEGES),
        },
    )
    actual = {row[0] for row in result.fetchall()}

    if actual != expected:
        raise AssertionError(
            f"{role} privileges on {qualified_table}: "
            f"expected {sorted(expected)}, got {sorted(actual)}"
        )


async def assert_column_privileges(
    conn,
    role: str,
    qualified_table: str,
    privilege: str,
    expected_columns: set[str],
) -> None:
    privilege = privilege.upper()
    if privilege not in {"SELECT", "INSERT", "UPDATE", "REFERENCES"}:
        raise ValueError(f"Unsupported column privilege: {privilege}")

    table_grant = await conn.scalar(
        text("""
            SELECT has_table_privilege(:role, :table_name, :privilege)
        """),
        {
            "role": role,
            "table_name": qualified_table,
            "privilege": privilege,
        },
    )

    if table_grant:
        raise AssertionError(
            f"{role} has table-level {privilege} on {qualified_table}; "
            "column-level assertion requires no table-level grant"
        )

    result = await conn.execute(
        text("""
            SELECT a.attname
            FROM pg_attribute AS a
            JOIN pg_class AS c ON c.oid = a.attrelid
            JOIN pg_namespace AS n ON n.oid = c.relnamespace
            WHERE n.nspname = :schema_name
              AND c.relname = :table_name
              AND a.attnum > 0
              AND NOT a.attisdropped
              AND has_column_privilege(
                  :role, c.oid, a.attnum, :privilege
              )
        """),
        {
            "role": role,
            "schema_name": qualified_table.split(".", 1)[0],
            "table_name": qualified_table.split(".", 1)[1],
            "privilege": privilege,
        },
    )
    actual = {row[0] for row in result.fetchall()}

    if actual != expected_columns:
        raise AssertionError(
            f"{role} column {privilege} privileges on {qualified_table}: "
            f"expected {sorted(expected_columns)}, "
            f"got {sorted(actual)}"
        )


async def assert_schema_privileges(
    conn,
    role: str,
    schema: str,
    expected: set[str],
) -> None:
    unknown = expected - SCHEMA_PRIVILEGES
    if unknown:
        raise ValueError(f"Unsupported schema privileges: {sorted(unknown)}")

    result = await conn.execute(
        text("""
            SELECT privilege
            FROM unnest(CAST(:privileges AS text[])) AS privilege
            WHERE has_schema_privilege(:role, :schema_name, privilege)
        """),
        {
            "role": role,
            "schema_name": schema,
            "privileges": sorted(SCHEMA_PRIVILEGES),
        },
    )
    actual = {row[0] for row in result.fetchall()}

    if actual != expected:
        raise AssertionError(
            f"{role} privileges on schema {schema}: "
            f"expected {sorted(expected)}, got {sorted(actual)}"
        )
