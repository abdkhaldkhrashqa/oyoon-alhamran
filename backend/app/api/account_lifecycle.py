from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_active_user, get_authenticated_user
from app.db.session import get_db
from app.schemas.account_lifecycle import (
    AccountStatusResponse,
    AccountStatusHistoryResponse,
    AccountStatusChangeRequest,
    AccountDeletionRequestResponse,
    AccountDeletionDecisionRequest,
)
from app.services import account_lifecycle_service as service


router = APIRouter(tags=["Account Lifecycle"])


def _user_id(current_user: dict) -> UUID:
    return UUID(str(current_user["id"]))


def _status_response(user) -> dict:
    return {
        "user_id": user.id,
        "account_status": user.account_status,
    }


# Applicant endpoints


@router.get(
    "/account/status",
    response_model=AccountStatusResponse,
)
async def get_my_account_status(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    user = await service.get_account_status(db, _user_id(current_user))
    return _status_response(user)


@router.get(
    "/account/status/history",
    response_model=list[AccountStatusHistoryResponse],
)
async def get_my_account_status_history(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await service.get_account_status_history(
        db,
        _user_id(current_user),
    )


@router.post(
    "/account/deletion-requests",
    response_model=AccountDeletionRequestResponse,
    status_code=201,
)
async def create_my_deletion_request(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await service.create_deletion_request(
        db,
        _user_id(current_user),
    )


@router.get(
    "/account/deletion-requests",
    response_model=list[AccountDeletionRequestResponse],
)
async def get_my_deletion_requests(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await service.list_deletion_requests(
        db,
        _user_id(current_user),
    )


@router.post(
    "/account/deletion-requests/{request_id}/cancel",
    response_model=AccountDeletionRequestResponse,
)
async def cancel_my_deletion_request(
    request_id: UUID,
    current_user: dict = Depends(get_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return await service.cancel_deletion_request(
        db,
        _user_id(current_user),
        request_id,
    )


# Admin endpoints


@router.get(
    "/admin/accounts/{user_id}/status",
    response_model=AccountStatusResponse,
)
async def admin_get_account_status(
    user_id: UUID,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    user = await service.admin_get_account_status(
        db,
        _user_id(current_user),
        user_id,
    )
    return _status_response(user)


@router.post(
    "/admin/accounts/{user_id}/suspend",
    response_model=AccountStatusResponse,
)
async def admin_suspend_account(
    user_id: UUID,
    payload: AccountStatusChangeRequest,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    user = await service.admin_change_account_status(
        db,
        _user_id(current_user),
        user_id,
        "suspended",
        payload.reason_code,
        payload.details,
    )
    return _status_response(user)


@router.post(
    "/admin/accounts/{user_id}/restrict",
    response_model=AccountStatusResponse,
)
async def admin_restrict_account(
    user_id: UUID,
    payload: AccountStatusChangeRequest,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    user = await service.admin_change_account_status(
        db,
        _user_id(current_user),
        user_id,
        "restricted",
        payload.reason_code,
        payload.details,
    )
    return _status_response(user)


@router.post(
    "/admin/accounts/{user_id}/activate",
    response_model=AccountStatusResponse,
)
async def admin_activate_account(
    user_id: UUID,
    payload: AccountStatusChangeRequest,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    user = await service.admin_change_account_status(
        db,
        _user_id(current_user),
        user_id,
        "active",
        payload.reason_code,
        payload.details,
    )
    return _status_response(user)


@router.get(
    "/admin/account-deletion-requests",
    response_model=list[AccountDeletionRequestResponse],
)
async def admin_list_deletion_requests(
    request_status: str | None = Query(default=None),
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await service.admin_list_deletion_requests(
        db,
        _user_id(current_user),
        request_status,
    )


@router.post(
    "/admin/account-deletion-requests/{request_id}/process",
    response_model=AccountDeletionRequestResponse,
)
async def admin_process_deletion_request(
    request_id: UUID,
    payload: AccountDeletionDecisionRequest,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await service.admin_process_deletion_request(
        db,
        _user_id(current_user),
        request_id,
        payload.reason_code,
        payload.details,
    )


@router.post(
    "/admin/account-deletion-requests/{request_id}/reject",
    response_model=AccountDeletionRequestResponse,
)
async def admin_reject_deletion_request(
    request_id: UUID,
    payload: AccountDeletionDecisionRequest,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await service.admin_reject_deletion_request(
        db,
        _user_id(current_user),
        request_id,
        payload.reason_code,
        payload.details,
    )
