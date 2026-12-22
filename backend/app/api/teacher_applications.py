from uuid import UUID

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.security import get_active_user

from app.schemas.teacher_application import (
    TeacherApplicationResponse,
    TeacherApplicationHistoryResponse,
    TeacherApplicationReject,
    TeacherApplicationApprove,
)

from app.services.teacher_application_service import (
    create_teacher_application,
    submit_teacher_application,
    withdraw_teacher_application,
    start_teacher_application_review,
    approve_teacher_application,
    reject_teacher_application,
    get_my_teacher_applications,
    get_my_teacher_application,
    get_my_teacher_application_history,
    list_teacher_applications,
    get_teacher_application_details,
    get_teacher_application_history,
)


router = APIRouter(tags=["Teacher Applications"])


def get_user_id(current_user: dict) -> UUID:
    return UUID(str(current_user["id"]))


# --------------------------------------------------
# Applicant endpoints
# --------------------------------------------------

@router.post(
    "/teacher-applications",
    response_model=TeacherApplicationResponse,
    status_code=201,
)
async def create_application(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_active_user),
):
    return await create_teacher_application(
        db,
        get_user_id(current_user),
    )


@router.get(
    "/teacher-applications/my",
    response_model=list[TeacherApplicationResponse],
)
async def get_my_applications(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_active_user),
):
    return await get_my_teacher_applications(
        db,
        get_user_id(current_user),
    )


@router.get(
    "/teacher-applications/my/{application_id}",
    response_model=TeacherApplicationResponse,
)
async def get_my_application(
    application_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_active_user),
):
    return await get_my_teacher_application(
        db,
        application_id,
        get_user_id(current_user),
    )


@router.get(
    "/teacher-applications/my/{application_id}/history",
    response_model=list[TeacherApplicationHistoryResponse],
)
async def get_my_application_history(
    application_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_active_user),
):
    return await get_my_teacher_application_history(
        db,
        application_id,
        get_user_id(current_user),
    )


@router.post(
    "/teacher-applications/{application_id}/submit",
    response_model=TeacherApplicationResponse,
)
async def submit_application(
    application_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_active_user),
):
    return await submit_teacher_application(
        db,
        application_id,
        get_user_id(current_user),
    )


@router.post(
    "/teacher-applications/{application_id}/withdraw",
    response_model=TeacherApplicationResponse,
)
async def withdraw_application(
    application_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_active_user),
):
    return await withdraw_teacher_application(
        db,
        application_id,
        get_user_id(current_user),
    )


# --------------------------------------------------
# Administrative endpoints
# --------------------------------------------------

@router.get(
    "/admin/teacher-applications",
    response_model=list[TeacherApplicationResponse],
)
async def admin_list_applications(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_active_user),
):
    return await list_teacher_applications(
        db=db,
        actor_user_id=get_user_id(current_user),
        status=status,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/admin/teacher-applications/{application_id}",
    response_model=TeacherApplicationResponse,
)
async def admin_get_application(
    application_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_active_user),
):
    return await get_teacher_application_details(
        db,
        application_id,
        get_user_id(current_user),
    )


@router.get(
    "/admin/teacher-applications/{application_id}/history",
    response_model=list[TeacherApplicationHistoryResponse],
)
async def admin_get_application_history(
    application_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_active_user),
):
    return await get_teacher_application_history(
        db,
        application_id,
        get_user_id(current_user),
    )


@router.post(
    "/admin/teacher-applications/{application_id}/review",
    response_model=TeacherApplicationResponse,
)
async def admin_start_review(
    application_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_active_user),
):
    return await start_teacher_application_review(
        db,
        application_id,
        get_user_id(current_user),
    )


@router.post(
    "/admin/teacher-applications/{application_id}/approve",
    response_model=TeacherApplicationResponse,
)
async def admin_approve_application(
    application_id: UUID,
    payload: TeacherApplicationApprove | None = Body(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_active_user),
):
    return await approve_teacher_application(
        db=db,
        application_id=application_id,
        actor_user_id=get_user_id(current_user),
        decision_reason=(
            payload.decision_reason if payload is not None else None
        ),
    )


@router.post(
    "/admin/teacher-applications/{application_id}/reject",
    response_model=TeacherApplicationResponse,
)
async def admin_reject_application(
    application_id: UUID,
    payload: TeacherApplicationReject,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_active_user),
):
    return await reject_teacher_application(
        db=db,
        application_id=application_id,
        actor_user_id=get_user_id(current_user),
            decision_reason=payload.decision_reason,    )