"""Remove stored content of deleted files whose first removal failed.

Run from backend/:  python -m scripts.purge_deleted_files
"""

import asyncio
import sys

import app.models  # noqa: F401  (registers tables that foreign keys point to)
from app.db.session import AsyncSessionLocal, engine
from app.services.file_service import purge_deleted_files
from app.services.file_storage import get_file_storage


async def main() -> int:
    try:
        async with AsyncSessionLocal() as db:
            purged, failed = await purge_deleted_files(db, get_file_storage())
    finally:
        await engine.dispose()
    print(f"Purged: {purged}; still failing: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    raise SystemExit(asyncio.run(main(), loop_factory=factory))
