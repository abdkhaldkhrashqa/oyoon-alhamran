import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url


EXPECTED_DATABASE = "oyoon_alhamran_test"
EXPECTED_MIGRATION_USER = "oyoon_migrator"
EXPECTED_APP_USER = "oyoon_app"


def assert_test_databases():
    env_file = Path(__file__).resolve().parents[1] / ".env"
    load_dotenv(env_file, override=False)

    migration_url = os.environ.get("MIGRATION_DATABASE_URL")
    test_url = os.environ.get("TEST_DATABASE_URL")

    if not migration_url:
        raise ValueError("MIGRATION_DATABASE_URL is not set")

    if not test_url:
        raise ValueError("TEST_DATABASE_URL is not set")

    migration = make_url(migration_url)
    test = make_url(test_url)

    if migration.database != EXPECTED_DATABASE:
        raise ValueError("migration database is not approved")

    if test.database != EXPECTED_DATABASE:
        raise ValueError("test database is not approved")

    if migration.username != EXPECTED_MIGRATION_USER:
        raise ValueError("migration user is not approved")

    if test.username != EXPECTED_APP_USER:
        raise ValueError("test user is not approved")

    return EXPECTED_DATABASE, EXPECTED_MIGRATION_USER, EXPECTED_APP_USER


def main():
    try:
        database, migration_user, app_user = assert_test_databases()
        print(
            f"OK db={database} "
            f"migrator_user={migration_user} "
            f"app_user={app_user}"
        )
        return 0
    except Exception as exc:
        print(f"FAIL: {str(exc).replace(chr(10), ' ')}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
