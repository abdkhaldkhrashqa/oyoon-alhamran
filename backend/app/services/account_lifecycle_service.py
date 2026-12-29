from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.account_status_history import AccountStatusHistory
from app.models.account_deletion_request import AccountDeletionRequest
from app.services.permission_service import user_has_permission


@asynccontextmanager
async def _atomic(db: AsyncSession):
    try:
        yield
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The requested operation conflicts with existing data.",
        )
    except Exception:
        await db.rollback()
        raise


async def _get_user(
    db: AsyncSession,
    user_id: UUID,
    lock: bool = False,
) -> User:
    statement = select(User).where(User.id == user_id)

    if lock:
        statement = statement.with_for_update()

    result = await db.execute(statement)
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    return user


async def _require_admin(
    db: AsyncSession,
    actor_user_id: UUID,
) -> User:
    actor = await _get_user(db, actor_user_id)

    if actor.account_status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is not active.",
        )

    has_permission = await user_has_permission(
        db=db,
        user_id=actor_user_id,
        permission_name="users.manage",
    )

    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to manage users.",
        )

    return actor


def _add_status_history(
    db: AsyncSession,
    user_id: UUID,
    old_status: str,
    new_status: str,
    actor_user_id: UUID | None,
    reason_code: str,
    details: str | None,
) -> None:
    db.add(
        AccountStatusHistory(
            user_id=user_id,
            old_status=old_status,
            new_status=new_status,
            actor_user_id=actor_user_id,
            reason_code=reason_code,
            details=details,
        )
    )


async def get_account_status(
    db: AsyncSession,
    user_id: UUID,
) -> User:
    return await _get_user(db, user_id)


async def get_account_status_history(
    db: AsyncSession,
    user_id: UUID,
) -> list[AccountStatusHistory]:
    await _get_user(db, user_id)

    result = await db.execute(
        select(AccountStatusHistory)
        .where(AccountStatusHistory.user_id == user_id)
        .order_by(AccountStatusHistory.occurred_at.desc())
    )

    return list(result.scalars().all())


async def create_deletion_request(
    db: AsyncSession,
    user_id: UUID,
) -> AccountDeletionRequest:
    async with _atomic(db):
        user = await _get_user(db, user_id, lock=True)

        if user.account_status != "active":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only active accounts can request deletion.",
            )

        existing = await db.execute(
            select(AccountDeletionRequest.id).where(
                AccountDeletionRequest.user_id == user_id,
                AccountDeletionRequest.status.in_(["pending", "processing"]),
            )
        )

        if existing.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An open deletion request already exists.",
            )

        request = AccountDeletionRequest(user_id=user_id)
        db.add(request)
        await db.flush()
        await db.refresh(request)

    return request


async def list_deletion_requests(
    db: AsyncSession,
    user_id: UUID,
) -> list[AccountDeletionRequest]:
    result = await db.execute(
        select(AccountDeletionRequest)
        .where(AccountDeletionRequest.user_id == user_id)
        .order_by(AccountDeletionRequest.requested_at.desc())
    )

    return list(result.scalars().all())


async def cancel_deletion_request(
    db: AsyncSession,
    user_id: UUID,
    request_id: UUID,
) -> AccountDeletionRequest:
    async with _atomic(db):
        user = await _get_user(db, user_id, lock=True)

        result = await db.execute(
            select(AccountDeletionRequest)
            .where(
                AccountDeletionRequest.id == request_id,
                AccountDeletionRequest.user_id == user_id,
            )
            .with_for_update()
        )

        request = result.scalar_one_or_none()

        if request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Deletion request not found.",
            )

        now = datetime.now(timezone.utc)

        if request.status not in {"pending", "processing"}:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This deletion request cannot be cancelled.",
            )

        if request.status == "processing":
            if request.scheduled_for is None or now >= request.scheduled_for:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="The deletion grace period has expired.",
                )

            if user.account_status != "pending_deletion":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="The account is not awaiting deletion.",
                )

            user.account_status = "active"

            _add_status_history(
                db=db,
                user_id=user_id,
                old_status="pending_deletion",
                new_status="active",
                actor_user_id=user_id,
                reason_code="deletion_cancelled",
                details="The user cancelled the deletion request.",
            )

        elif user.account_status != "active":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The account is not in a cancellable state.",
            )

        request.status = "cancelled"
        request.cancelled_at = now

        await db.flush()
        await db.refresh(request)

    return request
async def admin_get_account_status(
    db: AsyncSession,
    actor_user_id: UUID,
    target_user_id: UUID,
) -> User:
    await _require_admin(db, actor_user_id)
    return await _get_user(db, target_user_id)


async def admin_change_account_status(
    db: AsyncSession,
    actor_user_id: UUID,
    target_user_id: UUID,
    new_status: str,
    reason_code: str,
    details: str | None = None,
) -> User:
    if new_status not in {"active", "suspended", "restricted"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid account status transition target.",
        )

    async with _atomic(db):
        await _require_admin(db, actor_user_id)

        if actor_user_id == target_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot change your own account status.",
            )

        user = await _get_user(db, target_user_id, lock=True)
        old_status = user.account_status

        allowed = {
            "active": {"suspended", "restricted"},
            "suspended": {"active"},
            "restricted": {"active"},
        }

        if new_status not in allowed.get(old_status, set()):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot change account status from {old_status} to {new_status}.",
            )

        user.account_status = new_status

        _add_status_history(
            db=db,
            user_id=target_user_id,
            old_status=old_status,
            new_status=new_status,
            actor_user_id=actor_user_id,
            reason_code=reason_code,
            details=details,
        )

        await db.flush()
        await db.refresh(user)

    return user


async def admin_list_deletion_requests(
    db: AsyncSession,
    actor_user_id: UUID,
    request_status: str | None = None,
) -> list[AccountDeletionRequest]:
    await _require_admin(db, actor_user_id)

    statement = select(AccountDeletionRequest)

    if request_status is not None:
        allowed_statuses = {
            "pending",
            "processing",
            "cancelled",
            "completed",
            "rejected",
        }

        if request_status not in allowed_statuses:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid deletion request status.",
            )

        statement = statement.where(
            AccountDeletionRequest.status == request_status
        )

    result = await db.execute(
        statement.order_by(AccountDeletionRequest.requested_at.desc())
    )

    return list(result.scalars().all())


async def admin_process_deletion_request(
    db: AsyncSession,
    actor_user_id: UUID,
    request_id: UUID,
    reason_code: str,
    details: str | None = None,
) -> AccountDeletionRequest:
    async with _atomic(db):
        await _require_admin(db, actor_user_id)

        initial_result = await db.execute(
            select(AccountDeletionRequest.user_id).where(
                AccountDeletionRequest.id == request_id
            )
        )
        target_user_id = initial_result.scalar_one_or_none()

        if target_user_id is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Deletion request not found.",
            )

        if actor_user_id == target_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot process your own deletion request.",
            )

        user = await _get_user(db, target_user_id, lock=True)

        result = await db.execute(
            select(AccountDeletionRequest)
            .where(AccountDeletionRequest.id == request_id)
            .with_for_update()
        )
        request = result.scalar_one_or_none()

        if request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Deletion request not found.",
            )

        if request.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only pending deletion requests can be processed.",
            )

        if user.account_status != "active":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The account is not active.",
            )

        now = datetime.now(timezone.utc)

        user.account_status = "pending_deletion"
        request.status = "processing"
        request.scheduled_for = now + timedelta(days=30)
        request.decision_by_user_id = actor_user_id
        request.decision_reason_code = reason_code
        request.decision_details = details
        request.decided_at = now


        _add_status_history(
            db=db,
            user_id=target_user_id,
            old_status="active",
            new_status="pending_deletion",
            actor_user_id=actor_user_id,
            reason_code=reason_code,
            details=details,
        )

        await db.flush()
        await db.refresh(request)

    return request


async def admin_reject_deletion_request(
    db: AsyncSession,
    actor_user_id: UUID,
    request_id: UUID,
    reason_code: str,
    details: str | None = None,
) -> AccountDeletionRequest:
    async with _atomic(db):
        await _require_admin(db, actor_user_id)

        initial_result = await db.execute(
            select(AccountDeletionRequest.user_id).where(
                AccountDeletionRequest.id == request_id
            )
        )
        target_user_id = initial_result.scalar_one_or_none()

        if target_user_id is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Deletion request not found.",
            )

        if actor_user_id == target_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot reject your own deletion request.",
            )

        await _get_user(db, target_user_id, lock=True)

        result = await db.execute(
            select(AccountDeletionRequest)
            .where(AccountDeletionRequest.id == request_id)
            .with_for_update()
        )
        request = result.scalar_one_or_none()

        if request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Deletion request not found.",
            )

        if request.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only pending deletion requests can be rejected.",
            )

        request.status = "rejected"
        request.decision_by_user_id = actor_user_id
        request.decision_reason_code = reason_code
        request.decision_details = details
        request.decided_at = datetime.now(timezone.utc)

        await db.flush()
        await db.refresh(request)

    return request



