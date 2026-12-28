"""Private storage. Keys are generated here; callers never build paths."""

import asyncio
import hashlib
import os
import re
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from app.core.config import settings

BACKEND_DIR = Path(__file__).resolve().parents[2]
CHUNK_SIZE = 64 * 1024
KEY_PATTERN = re.compile(r"[0-9a-f]{2}/[0-9a-f]{32}")


class StorageError(Exception):
    pass


class FileTooLarge(Exception):
    pass


@dataclass(frozen=True)
class StagedFile:
    """A received upload that is still in a local temporary file."""

    path: Path
    size: int
    sha256: str


class FileStorage(Protocol):
    async def stage(self, chunks: AsyncIterator[bytes], max_bytes: int) -> StagedFile: ...
    async def publish(self, staged: StagedFile, key: str) -> None: ...
    async def discard(self, staged: StagedFile) -> None: ...
    async def open(self, key: str) -> AsyncIterator[bytes]: ...
    async def delete(self, key: str) -> None: ...


def new_storage_key() -> str:
    name = uuid.uuid4().hex
    return f"{name[:2]}/{name}"


class LocalFileStorage:
    """Stores files on local disk. The root must never be served statically."""

    def __init__(self, root: Path):
        self.root = Path(root).resolve()

    def _path(self, key: str) -> Path:
        if not KEY_PATTERN.fullmatch(key):
            raise StorageError("Invalid storage key")
        return self.root / "objects" / key

    async def stage(self, chunks: AsyncIterator[bytes], max_bytes: int) -> StagedFile:
        """Stream to disk, stopping as soon as max_bytes is passed."""
        path = self.root / "tmp" / uuid.uuid4().hex
        digest = hashlib.sha256()
        size = 0
        try:
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            handle = open(path, "xb")
        except OSError as exc:
            raise StorageError("Could not create a temporary file") from exc

        complete = False
        try:
            # Errors from the client stream are not storage errors: let them pass.
            async for chunk in chunks:
                size += len(chunk)
                if size > max_bytes:
                    raise FileTooLarge
                digest.update(chunk)
                try:
                    await asyncio.to_thread(handle.write, chunk)
                except OSError as exc:
                    raise StorageError("Could not write the upload") from exc
            try:
                handle.close()
            except OSError as exc:
                raise StorageError("Could not write the upload") from exc
            complete = True
        finally:
            # Also covers client disconnects and cancellation.
            if not complete:
                try:
                    handle.close()
                finally:
                    path.unlink(missing_ok=True)
        return StagedFile(path, size, digest.hexdigest())

    async def publish(self, staged: StagedFile, key: str) -> None:
        target = self._path(key)
        try:
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            os.replace(staged.path, target)
        except OSError as exc:
            raise StorageError("Could not store the file") from exc

    async def discard(self, staged: StagedFile) -> None:
        try:
            staged.path.unlink(missing_ok=True)
        except OSError as exc:
            raise StorageError("Could not remove a temporary file") from exc

    async def open(self, key: str) -> AsyncIterator[bytes]:
        try:
            handle = open(self._path(key), "rb")
        except OSError as exc:
            raise StorageError("Could not read the file") from exc

        async def iterate():
            try:
                while chunk := await asyncio.to_thread(handle.read, CHUNK_SIZE):
                    yield chunk
            finally:
                handle.close()

        return iterate()

    async def delete(self, key: str) -> None:
        try:
            self._path(key).unlink(missing_ok=True)
        except OSError as exc:
            raise StorageError("Could not delete the file") from exc


def get_file_storage() -> FileStorage:
    root = Path(settings.file_storage_dir)
    if not root.is_absolute():
        root = BACKEND_DIR / root
    return LocalFileStorage(root)
