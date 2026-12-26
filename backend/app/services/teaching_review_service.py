from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.answer import Answer
from app.models.points_ledger import PointsLedger
from app.models.role import Role
from app.models.teacher_profile import TeacherProfile
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.user_role import UserRole
from app.models.answer_rating import AnswerRating
from app.services.permission_service import user_has_permission


@asynccontextmanager
async def _atomic(db: AsyncSession):
    try:
        yield
        await db.commit()
    except Exception:
        await db.rollback()
        raise


async def _require_active_user(
    db: AsyncSession,
    user_id: UUID,
) -> User:
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")

    if user.account_status != "active":
        raise HTTPException(
            status_code=403,
            detail="Active account required.",
        )

    return user


async def _require_permission(
    db: AsyncSession,
    user_id: UUID,
    permission: str,
) -> None:
    if not await user_has_permission(db, user_id, permission):
        raise HTTPException(
            status_code=403,
            detail=f"Permission required: {permission}",
        )


async def list_teacher_answers_for_review(
    db: AsyncSession,
    reviewer_user_id: UUID,
    status: str = "submitted",
    limit: int = 50,
    offset: int = 0,
) -> list[Answer]:
    await _require_active_user(db, reviewer_user_id)
    await _require_permission(
        db,
        reviewer_user_id,
        "teaching.review",
    )

    if status not in {"submitted", "accepted", "rejected", "withdrawn"}:
        raise HTTPException(status_code=422, detail="Invalid answer status.")

    if not 1 <= limit <= 100 or offset < 0:
        raise HTTPException(status_code=400, detail="Invalid pagination parameters.")

    result = await db.execute(
        select(Answer)
        .where(Answer.status == status)
        .order_by(Answer.created_at.asc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def _award_accepted_answer_points(
    db: AsyncSession,
    answer: Answer,
    reviewer_user_id: UUID,
) -> PointsLedger | None:
    amount = settings.points_answer_accepted

    if amount == 0:
        return None

    key = f"answer_accepted:{answer.id}"

    existing = await db.execute(
        select(PointsLedger).where(
            PointsLedger.idempotency_key == key
        )
    )
    entry = existing.scalar_one_or_none()

    if entry is not None:
        return entry

    entry = PointsLedger(
        user_id=answer.teacher_user_id,
        delta=amount,
        reason_code="answer_accepted",
        ref_type="answer",
        ref_id=answer.id,
        idempotency_key=key,
        created_by_user_id=reviewer_user_id,
        note=None,
    )
    db.add(entry)
    await db.flush()
    return entry


async def accept_teacher_answer(
    db: AsyncSession,
    reviewer_user_id: UUID,
    answer_id: UUID,
    note: str | None = None,
) -> Answer:
    await _require_active_user(db, reviewer_user_id)
    await _require_permission(
        db,
        reviewer_user_id,
        "teaching.review",
    )

    if note is not None and len(note) > 1000:
        raise HTTPException(status_code=422, detail="Review note is too long.")

    async with _atomic(db):
        result = await db.execute(
            select(Answer)
            .where(Answer.id == answer_id)
            .with_for_update()
        )
        answer = result.scalar_one_or_none()

        if answer is None:
            raise HTTPException(status_code=404, detail="Answer not found.")

        if answer.status == "accepted":
            return answer

        if answer.status != "submitted":
            raise HTTPException(
                status_code=409,
                detail="Only submitted answers can be accepted.",
            )

        answer.status = "accepted"
        answer.reviewed_by_user_id = reviewer_user_id
        answer.reviewed_at = func.now()
        answer.review_note = note

        await db.flush()

        await _award_accepted_answer_points(
            db,
            answer,
            reviewer_user_id,
        )

        # Mark the associated question as answered.
        from app.models.student_question import StudentQuestion

        question_result = await db.execute(
            select(StudentQuestion)
            .where(StudentQuestion.id == answer.question_id)
            .with_for_update()
        )
        question = question_result.scalar_one_or_none()

        if question is not None:
            question.status = "answered"

        await db.flush()

    await db.refresh(answer)
    return answer


async def reject_teacher_answer(
    db: AsyncSession,
    reviewer_user_id: UUID,
    answer_id: UUID,
    reason: str,
) -> Answer:
    await _require_active_user(db, reviewer_user_id)
    await _require_permission(
        db,
        reviewer_user_id,
        "teaching.review",
    )

    reason = reason.strip()
    if not 1 <= len(reason) <= 1000:
        raise HTTPException(
            status_code=422,
            detail="Rejection reason must contain 1 to 1000 characters.",
        )

    async with _atomic(db):
        result = await db.execute(
            select(Answer)
            .where(Answer.id == answer_id)
            .with_for_update()
        )
        answer = result.scalar_one_or_none()

        if answer is None:
            raise HTTPException(status_code=404, detail="Answer not found.")

        if answer.status != "submitted":
            raise HTTPException(
                status_code=409,
                detail="Only submitted answers can be rejected.",
            )

        answer.status = "rejected"
        answer.reviewed_by_user_id = reviewer_user_id
        answer.reviewed_at = func.now()
        answer.review_note = reason
        await db.flush()

    await db.refresh(answer)
    return answer


async def adjust_points(
    db: AsyncSession,
    admin_user_id: UUID,
    user_id: UUID,
    delta: int,
    reason: str,
    idempotency_key: str,
) -> PointsLedger:
    await _require_active_user(db, admin_user_id)
    await _require_permission(db, admin_user_id, "points.adjust")

    if delta == 0 or abs(delta) > 100000:
        raise HTTPException(
            status_code=422,
            detail="Delta must be non-zero and no greater than 100000 in absolute value.",
        )

    reason = reason.strip()
    if not 5 <= len(reason) <= 500:
        raise HTTPException(
            status_code=422,
            detail="Reason must contain 5 to 500 characters.",
        )

    idempotency_key = idempotency_key.strip()
    if not idempotency_key or len(idempotency_key) > 120:
        raise HTTPException(
            status_code=422,
            detail="Invalid Idempotency-Key.",
        )

    existing = await db.execute(
        select(PointsLedger).where(
            PointsLedger.idempotency_key == idempotency_key
        )
    )
    existing_entry = existing.scalar_one_or_none()

    if existing_entry is not None:
        return existing_entry

    target_result = await db.execute(
        select(User).where(User.id == user_id)
    )
    if target_result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Target user not found.")

    async with _atomic(db):
        entry = PointsLedger(
            user_id=user_id,
            delta=delta,
            reason_code="manual_adjustment",
            ref_type=None,
            ref_id=None,
            idempotency_key=idempotency_key,
            created_by_user_id=admin_user_id,
            note=reason,
        )
        db.add(entry)

        try:
            await db.flush()
        except IntegrityError:
            # A concurrent request may have used the same key.
            await db.rollback()
            result = await db.execute(
                select(PointsLedger).where(
                    PointsLedger.idempotency_key == idempotency_key
                )
            )
            existing_entry = result.scalar_one_or_none()
            if existing_entry is not None:
                return existing_entry
            raise HTTPException(
                status_code=409,
                detail="Points adjustment conflicts with another operation.",
            )

    await db.refresh(entry)
    return entry


async def get_my_points(
    db: AsyncSession,
    user_id: UUID,
    limit: int = 50,
    offset: int = 0,
) -> dict:
    await _require_active_user(db, user_id)

    if not 1 <= limit <= 100 or offset < 0:
        raise HTTPException(status_code=400, detail="Invalid pagination parameters.")

    balance_result = await db.execute(
        select(func.coalesce(func.sum(PointsLedger.delta), 0))
        .where(PointsLedger.user_id == user_id)
    )
    balance = balance_result.scalar_one()

    entries_result = await db.execute(
        select(PointsLedger)
        .where(PointsLedger.user_id == user_id)
        .order_by(PointsLedger.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    return {
        "label": "points",
        "balance": int(balance),
        "entries": list(entries_result.scalars().all()),
    }


async def get_teacher_summary(
    db: AsyncSession,
    requester_user_id: UUID,
    teacher_user_id: UUID,
) -> dict:
    await _require_active_user(db, requester_user_id)

    teacher_result = await db.execute(
        select(User.id, UserProfile.display_name, UserProfile.username,
               TeacherProfile.specialization)
        .join(UserRole, UserRole.user_id == User.id)
        .join(Role, Role.id == UserRole.role_id)
        .join(UserProfile, UserProfile.user_id == User.id)
        .outerjoin(TeacherProfile, TeacherProfile.user_id == User.id)
        .where(
            User.id == teacher_user_id,
            User.account_status == "active",
            Role.name == "teacher",
            UserRole.revoked_at.is_(None),
        )
        .limit(1)
    )
    teacher = teacher_result.first()

    if teacher is None:
        raise HTTPException(status_code=404, detail="Teacher not found.")

    accepted_result = await db.execute(
        select(func.count(Answer.id))
        .where(
            Answer.teacher_user_id == teacher_user_id,
            Answer.status == "accepted",
        )
    )
    accepted_count = accepted_result.scalar_one()

    ratings_result = await db.execute(
        select(
            func.avg(AnswerRating.rating),
            func.count(AnswerRating.answer_id),
        )
        .join(Answer, Answer.id == AnswerRating.answer_id)
        .where(
            Answer.teacher_user_id == teacher_user_id,
            Answer.status == "accepted",
        )
    )
    rating_average, rating_count = ratings_result.one()

    return {
        "user_id": teacher.id,
        "display_name": teacher.display_name,
        "username": teacher.username,
        "specialization": teacher.specialization,
        "accepted_answers_count": accepted_count,
        "rating_average": (
            float(rating_average) if rating_average is not None else None
        ),
        "rating_count": rating_count,
    }
