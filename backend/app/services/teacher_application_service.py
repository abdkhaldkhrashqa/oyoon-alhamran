from contextlib import asynccontextmanager
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select, desc
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.role import Role
from app.models.user_role import UserRole
from app.models.teacher_application import TeacherApplication
from app.models.teacher_application_history import TeacherApplicationHistory
from app.models.teacher_profile import TeacherProfile

from app.services.permission_service import user_has_permission


APPLICATION_STATUSES = {
    "draft",
    "submitted",
    "under_review",
    "approved",
    "rejected",
    "withdrawn",
}

ACTIVE_APPLICATION_STATUSES = (
    "draft",
    "submitted",
    "under_review",
)

APPROVAL_PERMISSION = "teachers.approve"


# --------------------------------------------------
# Database transaction management
# --------------------------------------------------

@asynccontextmanager
async def _atomic(db: AsyncSession):
    """
    Execute database changes as one atomic transaction.
    """

    try:
        yield
        await db.commit()

    except IntegrityError as exc:
        await db.rollback()

        raise HTTPException(
            status_code=409,
            detail="The operation conflicts with existing database records.",
        ) from exc

    except Exception:
        await db.rollback()
        raise


# --------------------------------------------------
# Internal helpers
# --------------------------------------------------

async def _get_active_user(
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
            status_code=404,
            detail="User not found.",
        )

    if user.account_status != "active":
        raise HTTPException(
            status_code=403,
            detail="Active account required.",
        )

    return user


async def _require_approval_permission(
    db: AsyncSession,
    actor_user_id: UUID,
) -> User:
    """
    Verify that the reviewer has the required database permission.
    """

    actor = await _get_active_user(
        db,
        actor_user_id,
    )

    has_permission = await user_has_permission(
        db,
        actor.id,
        APPROVAL_PERMISSION,
    )

    if not has_permission:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to review teacher applications.",
        )

    return actor


async def _get_application(
    db: AsyncSession,
    application_id: UUID,
    lock: bool = False,
) -> TeacherApplication:

    statement = select(TeacherApplication).where(
        TeacherApplication.id == application_id
    )

    if lock:
        statement = statement.with_for_update()

    result = await db.execute(statement)
    application = result.scalar_one_or_none()

    if application is None:
        raise HTTPException(
            status_code=404,
            detail="Teacher application not found.",
        )

    return application


async def _get_owned_application(
    db: AsyncSession,
    application_id: UUID,
    user_id: UUID,
    lock: bool = False,
) -> TeacherApplication:

    statement = select(TeacherApplication).where(
        TeacherApplication.id == application_id,
        TeacherApplication.user_id == user_id,
    )

    if lock:
        statement = statement.with_for_update()

    result = await db.execute(statement)
    application = result.scalar_one_or_none()

    if application is None:
        raise HTTPException(
            status_code=404,
            detail="Teacher application not found.",
        )

    return application


async def _add_history(
    db: AsyncSession,
    application_id: UUID,
    old_status: str | None,
    new_status: str,
    actor_user_id: UUID | None = None,
    notes: str | None = None,
) -> None:

    history = TeacherApplicationHistory(
        application_id=application_id,
        old_status=old_status,
        new_status=new_status,
        actor_user_id=actor_user_id,
        notes=notes,
    )

    db.add(history)


async def _refresh_application(
    db: AsyncSession,
    application: TeacherApplication,
) -> TeacherApplication:

    await db.refresh(application)
    return application


def _validate_pagination(
    limit: int,
    offset: int,
) -> None:

    if not 1 <= limit <= 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100.",
        )

    if offset < 0:
        raise HTTPException(
            status_code=400,
            detail="Offset cannot be negative.",
        )


def _validate_review_reason(
    reason: str | None,
) -> str:

    if not reason or not reason.strip():
        raise HTTPException(
            status_code=400,
            detail="A rejection reason is required.",
        )

    return reason.strip()


# --------------------------------------------------
# Create application
# --------------------------------------------------

async def create_teacher_application(
    db: AsyncSession,
    user_id: UUID,
) -> TeacherApplication:
    """
    Create a new draft teacher application.

    Only one active application is allowed per user.
    """

    async with _atomic(db):

        user = await _get_active_user(
            db,
            user_id,
            lock=True,
        )

        existing_approved = await db.execute(
            select(TeacherApplication.id).where(
                TeacherApplication.user_id == user.id,
                TeacherApplication.status == "approved",
            ).limit(1)
        )

        if existing_approved.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=409,
                detail="This user has already been approved as a teacher.",
            )

        existing_profile = await db.execute(
            select(TeacherProfile.id).where(
                TeacherProfile.user_id == user.id
            ).limit(1)
        )

        if existing_profile.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=409,
                detail="A teacher profile already exists for this user.",
            )

        existing_application = await db.execute(
            select(TeacherApplication.id).where(
                TeacherApplication.user_id == user.id,
                TeacherApplication.status.in_(
                    ACTIVE_APPLICATION_STATUSES
                ),
            ).limit(1)
        )

        if existing_application.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=409,
                detail="An active teacher application already exists.",
            )

        application = TeacherApplication(
            user_id=user.id,
            status="draft",
        )

        db.add(application)

        await db.flush()

        await _add_history(
            db=db,
            application_id=application.id,
            old_status=None,
            new_status="draft",
            actor_user_id=user.id,
            notes="Teacher application created.",
        )

    return await _refresh_application(db, application)


# --------------------------------------------------
# Submit application
# --------------------------------------------------

async def submit_teacher_application(
    db: AsyncSession,
    application_id: UUID,
    user_id: UUID,
) -> TeacherApplication:
    """
    Submit a draft application for administrative review.
    """

    async with _atomic(db):

        await _get_active_user(db, user_id)

        application = await _get_owned_application(
            db,
            application_id,
            user_id,
            lock=True,
        )

        if application.status != "draft":
            raise HTTPException(
                status_code=409,
                detail="Only draft applications can be submitted.",
            )

        old_status = application.status

        application.status = "submitted"
        application.submitted_at = datetime.now(timezone.utc)

        await _add_history(
            db=db,
            application_id=application.id,
            old_status=old_status,
            new_status="submitted",
            actor_user_id=user_id,
            notes="Application submitted for review.",
        )

    return await _refresh_application(db, application)


# --------------------------------------------------
# Withdraw application
# --------------------------------------------------

async def withdraw_teacher_application(
    db: AsyncSession,
    application_id: UUID,
    user_id: UUID,
) -> TeacherApplication:
    """
    Withdraw a submitted application.
    """

    async with _atomic(db):

        await _get_active_user(db, user_id)

        application = await _get_owned_application(
            db,
            application_id,
            user_id,
            lock=True,
        )

        if application.status != "submitted":
            raise HTTPException(
                status_code=409,
                detail="Only submitted applications can be withdrawn.",
            )

        old_status = application.status

        application.status = "withdrawn"

        await _add_history(
            db=db,
            application_id=application.id,
            old_status=old_status,
            new_status="withdrawn",
            actor_user_id=user_id,
            notes="Application withdrawn by applicant.",
        )

    return await _refresh_application(db, application)


# --------------------------------------------------
# Start application review
# --------------------------------------------------

async def start_teacher_application_review(
    db: AsyncSession,
    application_id: UUID,
    actor_user_id: UUID,
) -> TeacherApplication:
    """
    Move a submitted application into administrative review.
    """

    async with _atomic(db):

        actor = await _require_approval_permission(
            db,
            actor_user_id,
        )

        application = await _get_application(
            db,
            application_id,
            lock=True,
        )

        if application.user_id == actor.id:
            raise HTTPException(
                status_code=403,
                detail="Users cannot review their own applications.",
            )

        if application.status != "submitted":
            raise HTTPException(
                status_code=409,
                detail="Only submitted applications can enter review.",
            )

        old_status = application.status

        application.status = "under_review"

        await _add_history(
            db=db,
            application_id=application.id,
            old_status=old_status,
            new_status="under_review",
            actor_user_id=actor.id,
            notes="Administrative review started.",
        )

    return await _refresh_application(db, application)


# --------------------------------------------------
# Approve application
# --------------------------------------------------

async def approve_teacher_application(
    db: AsyncSession,
    application_id: UUID,
    actor_user_id: UUID,
    decision_reason: str | None = None,
) -> TeacherApplication:
    """
    Approve an application and create the teacher profile and role.

    All approval operations are committed together.
    """

    async with _atomic(db):

        actor = await _require_approval_permission(
            db,
            actor_user_id,
        )

        application = await _get_application(
            db,
            application_id,
            lock=True,
        )

        if application.user_id == actor.id:
            raise HTTPException(
                status_code=403,
                detail="Users cannot approve their own applications.",
            )

        if application.status != "under_review":
            raise HTTPException(
                status_code=409,
                detail="Only applications under review can be approved.",
            )

        applicant = await _get_active_user(
            db,
            application.user_id,
            lock=True,
        )

        old_status = application.status

        # Locate the teacher role.
        role_result = await db.execute(
            select(Role).where(
                Role.name == "teacher"
            )
        )

        teacher_role = role_result.scalar_one_or_none()

        if teacher_role is None:
            raise RuntimeError(
                "The teacher role does not exist in the database."
            )

        # Create a professional profile only if one does not exist.
        profile_result = await db.execute(
            select(TeacherProfile).where(
                TeacherProfile.user_id == applicant.id
            )
        )

        profile = profile_result.scalar_one_or_none()

        if profile is None:
            profile = TeacherProfile(
                user_id=applicant.id,
            )

            db.add(profile)

        # Assign the teacher role only if it is not already active.
        active_role_result = await db.execute(
            select(UserRole).where(
                UserRole.user_id == applicant.id,
                UserRole.role_id == teacher_role.id,
                UserRole.revoked_at.is_(None),
            )
        )

        active_role = active_role_result.scalar_one_or_none()

        if active_role is None:
            teacher_assignment = UserRole(
                user_id=applicant.id,
                role_id=teacher_role.id,
                assigned_by_user_id=actor.id,
                assigned_at=datetime.now(timezone.utc),
            )

            db.add(teacher_assignment)

        application.status = "approved"
        application.reviewed_at = datetime.now(timezone.utc)
        application.reviewed_by_user_id = actor.id
        application.decision_reason = (
            decision_reason.strip()
            if decision_reason and decision_reason.strip()
            else None
        )

        await _add_history(
            db=db,
            application_id=application.id,
            old_status=old_status,
            new_status="approved",
            actor_user_id=actor.id,
            notes=application.decision_reason or "Application approved.",
        )

    return await _refresh_application(db, application)


# --------------------------------------------------
# Reject application
# --------------------------------------------------

async def reject_teacher_application(
    db: AsyncSession,
    application_id: UUID,
    actor_user_id: UUID,
    decision_reason: str,
) -> TeacherApplication:
    """
    Reject an application with a mandatory reason.
    """

    reason = _validate_review_reason(decision_reason)

    async with _atomic(db):

        actor = await _require_approval_permission(
            db,
            actor_user_id,
        )

        application = await _get_application(
            db,
            application_id,
            lock=True,
        )

        if application.user_id == actor.id:
            raise HTTPException(
                status_code=403,
                detail="Users cannot reject their own applications.",
            )

        if application.status != "under_review":
            raise HTTPException(
                status_code=409,
                detail="Only applications under review can be rejected.",
            )

        old_status = application.status

        application.status = "rejected"
        application.reviewed_at = datetime.now(timezone.utc)
        application.reviewed_by_user_id = actor.id
        application.decision_reason = reason

        await _add_history(
            db=db,
            application_id=application.id,
            old_status=old_status,
            new_status="rejected",
            actor_user_id=actor.id,
            notes=reason,
        )

    return await _refresh_application(db, application)


# --------------------------------------------------
# Get applicant applications
# --------------------------------------------------

async def get_my_teacher_applications(
    db: AsyncSession,
    user_id: UUID,
) -> list[TeacherApplication]:

    await _get_active_user(db, user_id)

    result = await db.execute(
        select(TeacherApplication)
        .where(TeacherApplication.user_id == user_id)
        .order_by(desc(TeacherApplication.created_at))
    )

    return list(result.scalars().all())


# --------------------------------------------------
# Get applicant application details
# --------------------------------------------------

async def get_my_teacher_application(
    db: AsyncSession,
    application_id: UUID,
    user_id: UUID,
) -> TeacherApplication:

    await _get_active_user(db, user_id)

    return await _get_owned_application(
        db,
        application_id,
        user_id,
    )


# --------------------------------------------------
# Get applicant application history
# --------------------------------------------------

async def get_my_teacher_application_history(
    db: AsyncSession,
    application_id: UUID,
    user_id: UUID,
) -> list[TeacherApplicationHistory]:

    await _get_active_user(db, user_id)

    await _get_owned_application(
        db,
        application_id,
        user_id,
    )

    result = await db.execute(
        select(TeacherApplicationHistory)
        .where(
            TeacherApplicationHistory.application_id == application_id
        )
        .order_by(
            TeacherApplicationHistory.created_at.asc()
        )
    )

    return list(result.scalars().all())


# --------------------------------------------------
# Administrative application listing
# --------------------------------------------------

async def list_teacher_applications(
    db: AsyncSession,
    actor_user_id: UUID,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[TeacherApplication]:

    _validate_pagination(limit, offset)

    await _require_approval_permission(
        db,
        actor_user_id,
    )

    statement = select(TeacherApplication)

    if status is not None:

        if status not in APPLICATION_STATUSES:
            raise HTTPException(
                status_code=400,
                detail="Invalid application status.",
            )

        statement = statement.where(
            TeacherApplication.status == status
        )

    statement = (
        statement
        .order_by(desc(TeacherApplication.created_at))
        .limit(limit)
        .offset(offset)
    )

    result = await db.execute(statement)

    return list(result.scalars().all())


# --------------------------------------------------
# Administrative application details
# --------------------------------------------------

async def get_teacher_application_details(
    db: AsyncSession,
    application_id: UUID,
    actor_user_id: UUID,
) -> TeacherApplication:

    await _require_approval_permission(
        db,
        actor_user_id,
    )

    return await _get_application(
        db,
        application_id,
    )


# --------------------------------------------------
# Administrative application history
# --------------------------------------------------

async def get_teacher_application_history(
    db: AsyncSession,
    application_id: UUID,
    actor_user_id: UUID,
) -> list[TeacherApplicationHistory]:

    await _require_approval_permission(
        db,
        actor_user_id,
    )

    await _get_application(
        db,
        application_id,
    )

    result = await db.execute(
        select(TeacherApplicationHistory)
        .where(
            TeacherApplicationHistory.application_id == application_id
        )
        .order_by(
            TeacherApplicationHistory.created_at.asc()
        )
    )

    return list(result.scalars().all())