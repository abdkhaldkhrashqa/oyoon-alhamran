"""Upload, access, deletion and upload limits for private files."""

import asyncio
import logging
import unicodedata
from collections.abc import AsyncIterator
from datetime import datetime, timezone
from uuid import UUID

from app.models.user import User
from app.models.account_deletion_request import AccountDeletionRequest
from app.models.account_status_history import AccountStatusHistory

from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.private_file import PrivateFile, PrivateFileEvent
from app.services.billing_entitlement_service import EntitlementService, period_window
from app.services.file_storage import (
    FileStorage,
    FileTooLarge,
    StagedFile,
    StorageError,
    new_storage_key,
)
from app.services.file_validation import FileType, detect_file_type

logger = logging.getLogger(__name__)


def _error(status_code: int, code: str, message: str, **details) -> HTTPException:
    detail = {"code": code, "message": message}
    if details:
        detail["details"] = details
    return HTTPException(status_code=status_code, detail=detail)


def _storage_unavailable() -> HTTPException:
    return _error(503, "STORAGE_UNAVAILABLE", "File storage is unavailable.")


def clean_name(filename: str) -> str:
    """A display name only. It is never used to build a path."""
    name = filename.replace("\\", "/").rsplit("/", 1)[-1]
    # Category C covers control characters and right-to-left override tricks.
    name = "".join(c for c in name if unicodedata.category(c)[0] != "C")
    return name.strip(" .") or "file"


def _with_extension(name: str, kind: FileType) -> str:
    """Make the download name agree with what the content really is."""
    if name.lower().endswith(kind.extensions):
        return name[:200]
    extension = kind.extensions[0]
    return name[: 200 - len(extension)] + extension


async def _limits(db: AsyncSession, user_id: UUID) -> dict:
    limits = await EntitlementService(db).get_limits(user_id)
    for key in ("file_uploads", "max_file_size_bytes"):
        if key not in limits:
            raise RuntimeError(f"Limit '{key}' is not configured for this plan.")
    return limits


async def count_uploads(db: AsyncSession, user_id: UUID, since: datetime | None) -> int:
    """Deleted files still count, so deleting cannot reset the allowance."""
    statement = select(func.count()).select_from(PrivateFile).where(
        PrivateFile.owner_user_id == user_id
    )
    if since is not None:
        statement = statement.where(PrivateFile.created_at >= since)
    return (await db.execute(statement)).scalar_one()


async def upload_file(
    db: AsyncSession,
    storage: FileStorage,
    user_id: UUID,
    filename: str,
    chunks: AsyncIterator[bytes],
    declared_length: int | None,
) -> tuple[PrivateFile, bool]:
    """Return (record, is_duplicate)."""
    plan_maximum = (await _limits(db, user_id))["max_file_size_bytes"].limit
    maximum = min(plan_maximum, settings.file_max_upload_bytes)
    # Release the connection while the client is still sending.
    await db.commit()

    too_large = _error(413, "FILE_TOO_LARGE", "The file is too large.", max_bytes=maximum)
    if declared_length is not None and declared_length > maximum:
        raise too_large

    try:
        staged = await storage.stage(chunks, maximum)
    except FileTooLarge:
        raise too_large from None
    except StorageError:
        logger.exception("Staging an upload failed")
        raise _storage_unavailable() from None

    try:
        if staged.size == 0:
            raise _error(400, "EMPTY_FILE", "The file is empty.")
        try:
            kind = await asyncio.to_thread(detect_file_type, staged.path)
        except OSError:
            logger.exception("Inspecting an upload failed")
            raise _storage_unavailable() from None
        if kind is None:
            raise _error(
                415,
                "UNSUPPORTED_FILE_TYPE",
                "Allowed: PDF, PNG, JPEG, WEBP, DOCX, PPTX, XLSX and UTF-8 text.",
            )
        return await _record_upload(
            db, storage, user_id, _with_extension(clean_name(filename), kind), kind, staged
        )
    finally:
        try:
            await storage.discard(staged)
        except StorageError:
            logger.exception("A temporary upload was left behind")


async def _record_upload(
    db: AsyncSession,
    storage: FileStorage,
    user_id: UUID,
    name: str,
    kind: FileType,
    staged: StagedFile,
) -> tuple[PrivateFile, bool]:
    key = None
    try:
        # One upload per user at a time from here to commit: no overshoot.
        await db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": f"file_uploads:{user_id}"},
        )

        existing = (
            await db.execute(
                select(PrivateFile).where(
                    PrivateFile.owner_user_id == user_id,
                    PrivateFile.sha256 == staged.sha256,
                    PrivateFile.deleted_at.is_(None),
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            await db.commit()
            return existing, True

        limit = (await _limits(db, user_id))["file_uploads"]
        since, _ = period_window(limit.period)
        used = await count_uploads(db, user_id, since)
        await EntitlementService(db).require(user_id, "file_uploads", used=used)

        record = PrivateFile(
            owner_user_id=user_id,
            original_name=name,
            content_type=kind.content_type,
            size_bytes=staged.size,
            sha256=staged.sha256,
            storage_key=new_storage_key(),
        )
        db.add(record)
        await db.flush()
        db.add(PrivateFileEvent(file_id=record.id, actor_user_id=user_id, action="uploaded"))
        await db.flush()
        await db.refresh(record)

        await storage.publish(staged, record.storage_key)
        key = record.storage_key
        await db.commit()
        return record, False
    except BaseException as exc:
        await db.rollback()
        if key is not None:
            try:
                await storage.delete(key)
            except StorageError:
                logger.exception("Orphaned stored object %s", key)
        if isinstance(exc, StorageError):
            logger.exception("Storing an upload failed")
            raise _storage_unavailable() from None
        raise


async def get_file(
    db: AsyncSession,
    file_id: UUID,
    owner_user_id: UUID | None,
    lock: bool = False,
) -> PrivateFile:
    """owner_user_id=None is only for callers that checked files.manage."""
    statement = select(PrivateFile).where(
        PrivateFile.id == file_id, PrivateFile.deleted_at.is_(None)
    )
    if owner_user_id is not None:
        statement = statement.where(PrivateFile.owner_user_id == owner_user_id)
    if lock:
        statement = statement.with_for_update()

    record = (await db.execute(statement)).scalar_one_or_none()
    if record is None:
        # Same answer for "missing" and "not yours".
        raise _error(404, "FILE_NOT_FOUND", "File not found.")
    return record


async def list_files(
    db: AsyncSession, owner_user_id: UUID, limit: int, offset: int
) -> list[PrivateFile]:
    result = await db.execute(
        select(PrivateFile)
        .where(
            PrivateFile.owner_user_id == owner_user_id,
            PrivateFile.deleted_at.is_(None),
        )
        .order_by(PrivateFile.created_at.desc(), PrivateFile.id)
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def open_file(
    db: AsyncSession,
    storage: FileStorage,
    file_id: UUID,
    actor_user_id: UUID,
    owner_user_id: UUID | None,
) -> tuple[PrivateFile, AsyncIterator[bytes]]:
    record = await get_file(db, file_id, owner_user_id)
    try:
        content = await storage.open(record.storage_key)
    except StorageError:
        logger.exception("Stored object unreadable for file %s", record.id)
        raise _storage_unavailable() from None

    db.add(
        PrivateFileEvent(file_id=record.id, actor_user_id=actor_user_id, action="downloaded")
    )
    await db.commit()
    return record, content


async def delete_file(
    db: AsyncSession,
    storage: FileStorage,
    file_id: UUID,
    actor_user_id: UUID,
    owner_user_id: UUID | None,
) -> None:
    record = await get_file(db, file_id, owner_user_id, lock=True)
    record.deleted_at = datetime.now(timezone.utc)
    db.add(
        PrivateFileEvent(file_id=record.id, actor_user_id=actor_user_id, action="deleted")
    )
    await db.commit()

    # Access is already revoked. A failed removal is retried by the purge script.
    await _purge(db, storage, record)


async def _purge(db: AsyncSession, storage: FileStorage, record: PrivateFile) -> bool:
    try:
        await storage.delete(record.storage_key)
    except StorageError:
        logger.exception("Could not purge file %s", record.id)
        return False
    record.purged_at = datetime.now(timezone.utc)
    await db.commit()
    return True


async def purge_deleted_files(
    db: AsyncSession,
    storage: FileStorage,
    limit: int = 500,
    owner_user_id: UUID | None = None,
) -> tuple[int, int]:
    """Retry removal of deleted files, optionally for one owner."""
    query = (
        select(PrivateFile)
        .where(
            PrivateFile.deleted_at.is_not(None),
            PrivateFile.purged_at.is_(None),
        )
        .order_by(PrivateFile.deleted_at)
        .limit(limit)
    )

    if owner_user_id is not None:
        query = query.where(PrivateFile.owner_user_id == owner_user_id)

    result = await db.execute(query)
    records = list(result.scalars().all())

    purged = 0
    for record in records:
        purged += await _purge(db, storage, record)

    return purged, len(records) - purged

async def get_usage(db: AsyncSession, user_id: UUID) -> dict:
    limits = await _limits(db, user_id)
    uploads = limits["file_uploads"]
    since, resets_at = period_window(uploads.period)
    effective = await EntitlementService(db).get_effective_plan(user_id)
    stored_files, stored_bytes = (
        await db.execute(
            select(func.count(), func.coalesce(func.sum(PrivateFile.size_bytes), 0)).where(
                PrivateFile.owner_user_id == user_id,
                PrivateFile.deleted_at.is_(None),
            )
        )
    ).one()
    return {
        "plan_code": effective.plan.code,
        "uploads_used": await count_uploads(db, user_id, since),
        "uploads_limit": uploads.limit,
        "period": uploads.period,
        "resets_at": resets_at,
        "max_file_size_bytes": min(
            limits["max_file_size_bytes"].limit, settings.file_max_upload_bytes
        ),
        "stored_files": stored_files,
        "stored_bytes": int(stored_bytes),
    }
async def process_due_account_deletions(
    db: AsyncSession,
    storage: FileStorage,
    limit: int = 100,
) -> tuple[int, int]:
    """Process expired account deletion requests.

    Returns (completed_accounts, accounts_waiting_for_file_purge).
    """
    now = datetime.now(timezone.utc)

    candidates_result = await db.execute(
        select(
            AccountDeletionRequest.id,
            AccountDeletionRequest.user_id,
        )
        .where(
            AccountDeletionRequest.status == "processing",
            AccountDeletionRequest.scheduled_for <= now,
        )
        .order_by(AccountDeletionRequest.scheduled_for)
        .limit(limit)
    )

    candidates = list(candidates_result.all())
    completed = 0
    waiting = 0

    for request_id, user_id in candidates:
        # Lock the user first to match the cancellation lock order.
        user_result = await db.execute(
            select(User)
            .where(User.id == user_id)
            .with_for_update()
        )
        user = user_result.scalar_one_or_none()

        if user is None:
            logger.error("User %s for deletion request %s not found.", user_id, request_id)
            waiting += 1
            continue

        request_result = await db.execute(
            select(AccountDeletionRequest)
            .where(
                AccountDeletionRequest.id == request_id,
                AccountDeletionRequest.user_id == user_id,
                AccountDeletionRequest.status == "processing",
                AccountDeletionRequest.scheduled_for <= now,
            )
            .with_for_update(skip_locked=True)
        )
        request = request_result.scalar_one_or_none()

        if request is None:
            await db.rollback()
            continue

        actor_user_id = request.decision_by_user_id

        if actor_user_id is None:
            logger.error("Deletion request %s has no decision actor.", request_id)
            await db.rollback()
            waiting += 1
            continue

        if user.account_status != "pending_deletion":
            logger.error(
                "User %s has unexpected status %s.",
                user_id,
                user.account_status,
            )
            await db.rollback()
            waiting += 1
            continue

        files_result = await db.execute(
            select(PrivateFile)
            .where(
                PrivateFile.owner_user_id == user_id,
                PrivateFile.deleted_at.is_(None),
            )
            .with_for_update()
        )

        active_files = list(files_result.scalars().all())

        for record in active_files:
            record.deleted_at = now
            db.add(
                PrivateFileEvent(
                    file_id=record.id,
                    actor_user_id=actor_user_id,
                    action="deleted",
                )
            )

        # Persist logical deletion before attempting physical removal.
        await db.commit()

        _, failed = await purge_deleted_files(
            db,
            storage,
            owner_user_id=user_id,
        )

        remaining_result = await db.execute(
            select(func.count())
            .select_from(PrivateFile)
            .where(
                PrivateFile.owner_user_id == user_id,
                PrivateFile.purged_at.is_(None),
            )
        )
        remaining = remaining_result.scalar_one()

        if failed or remaining:
            waiting += 1
            continue

        final_user_result = await db.execute(
            select(User)
            .where(User.id == user_id)
            .with_for_update()
        )
        final_user = final_user_result.scalar_one_or_none()

        final_request_result = await db.execute(
            select(AccountDeletionRequest)
            .where(AccountDeletionRequest.id == request_id)
            .with_for_update()
        )
        final_request = final_request_result.scalar_one_or_none()

        if (
            final_user is None
            or final_request is None
            or final_user.account_status != "pending_deletion"
            or final_request.status != "processing"
        ):
            await db.rollback()
            waiting += 1
            continue

        final_user.account_status = "deleted"
        final_request.status = "completed"
        final_request.completed_at = datetime.now(timezone.utc)

        db.add(
            AccountStatusHistory(
                user_id=user_id,
                old_status="pending_deletion",
                new_status="deleted",
                actor_user_id=actor_user_id,
                reason_code="account_deletion_completed",
                details="Account deletion completed after the grace period.",
            )
        )

        await db.commit()
        completed += 1

    return completed, waiting