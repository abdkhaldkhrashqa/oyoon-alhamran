import pytest

from tests.helpers.privileges import (
    assert_column_privileges,
    assert_table_privileges,
)


@pytest.mark.asyncio
async def test_app_role_permissions_on_identity_tables(admin_conn):
    await assert_table_privileges(
        admin_conn,
        "oyoon_app",
        "identity.permissions",
        {"SELECT"},
    )

    await assert_table_privileges(
        admin_conn,
        "oyoon_app",
        "identity.user_roles",
        {"SELECT", "INSERT", "DELETE"},
    )

    await assert_column_privileges(
        admin_conn,
        "oyoon_app",
        "identity.permissions",
        "INSERT",
        set(),
    )

    await assert_column_privileges(
        admin_conn,
        "oyoon_app",
        "identity.user_roles",
        "UPDATE",
        set(),
    )
