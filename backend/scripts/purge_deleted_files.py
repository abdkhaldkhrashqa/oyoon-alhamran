"""Purge deleted files and process expired account deletion requests."""

import asyncio
import sys

import app.models  # noqa: F401
from app.db.session import AsyncSessionLocal, engine
from app.services.file_service import (
    process_due_account_deletions,
    purge_deleted_files,
)
from app.services.file_storage import get_file_storage


async def main() -> int:
    try:
        storage = get_file_storage()

        async with AsyncSessionLocal() as db:
            completed, waiting = await process_due_account_deletions(
                db,
                storage,
            )

            purged, failed = await purge_deleted_files(db, storage)

        print(
            f"Completed accounts: {completed}; "
            f"accounts waiting for purge: {waiting}; "
            f"files purged: {purged}; "
            f"files still failing: {failed}"
        )

        return 1 if waiting or failed else 0
    finally:
        await engine.dispose()


if __name__ == "__main__":
    factory = (
        asyncio.SelectorEventLoop
        if sys.platform == "win32"
        else None
    )
    raise SystemExit(asyncio.run(main(), loop_factory=factory))