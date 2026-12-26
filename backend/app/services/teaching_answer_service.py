from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.answer import Answer
from app.models.answer_rating import AnswerRating
from app.models.student_question import StudentQuestion
from app.models.user import User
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


async def _require_answer_permission(
    db: AsyncSession,
    user_id: UUID,
) -> None:
    allowed = await user_has_permission(
        db,
        user_id,
        "teaching.answer",
    )

    if not allowed:
        raise HTTPException(
            status_code=403,
            detail="Permission required: teaching.answer",
        )


async def list_open_questions_for_teacher(
    db: AsyncSession,
    teacher_user_id: UUID,
    language_code: str | None = None,
    subject_contains: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict]:
    await _require_active_user(db, teacher_user_id)
    await _require_answer_permission(db, teacher_user_id)

    if not 1 <= limit <= 100 or offset < 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid pagination parameters.",
        )

    statement = select(StudentQuestion).where(
        StudentQuestion.status == "open"
    )

    if language_code:
        statement = statement.where(
            StudentQuestion.language_code == language_code
        )

    if subject_contains:
        statement = statement.where(
            StudentQuestion.subject_label.ilike(
                f"%{subject_contains.strip()}%"
            )
        )

    result = await db.execute(
        statement
        .order_by(StudentQuestion.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    # Teacher responses intentionally exclude all asker identity fields.
    return [
        {
            "id": question.id,
            "subject_label": question.subject_label,
            "language_code": question.language_code,
            "body": question.body,
            "status": question.status,
            "created_at": question.created_at,
        }
        for question in result.scalars().all()
    ]


async def submit_answer(
    db: AsyncSession,
    teacher_user_id: UUID,
    question_id: UUID,
    body: str,
    external_video_url: str | None = None,
) -> Answer:
    await _require_active_user(db, teacher_user_id)
    await _require_answer_permission(db, teacher_user_id)

    body = body.strip()

    if not 10 <= len(body) <= 8000:
        raise HTTPException(
            status_code=422,
            detail="Answer body must contain 10 to 8000 characters.",
        )

    if external_video_url is not None:
        external_video_url = external_video_url.strip()
        if not external_video_url.startswith("https://"):
            raise HTTPException(
                status_code=422,
                detail="External video URL must start with https://.",
            )
        if len(external_video_url) > 2048:
            raise HTTPException(
                status_code=422,
                detail="External video URL is too long.",
            )

    async with _atomic(db):
        result = await db.execute(
            select(StudentQuestion)
            .where(StudentQuestion.id == question_id)
            .with_for_update()
        )
        question = result.scalar_one_or_none()

        if question is None:
            raise HTTPException(
                status_code=404,
                detail="Question not found.",
            )

        if question.asker_user_id == teacher_user_id:
            raise HTTPException(
                status_code=403,
                detail="SELF_ANSWER_FORBIDDEN",
            )

        if question.status != "open":
            raise HTTPException(
                status_code=409,
                detail="Question is not open for answers.",
            )

        answer = Answer(
            question_id=question_id,
            teacher_user_id=teacher_user_id,
            body=body,
            external_video_url=external_video_url,
            status="submitted",
        )
        db.add(answer)

        try:
            await db.flush()
        except IntegrityError as exc:
            raise HTTPException(
                status_code=409,
                detail="An active answer from this teacher already exists.",
            ) from exc

    await db.refresh(answer)
    return answer


async def list_my_answers(
    db: AsyncSession,
    teacher_user_id: UUID,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Answer]:
    await _require_active_user(db, teacher_user_id)
    await _require_answer_permission(db, teacher_user_id)

    if not 1 <= limit <= 100 or offset < 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid pagination parameters.",
        )

    statement = select(Answer).where(
        Answer.teacher_user_id == teacher_user_id
    )

    if status:
        allowed_statuses = {
            "submitted",
            "accepted",
            "rejected",
            "withdrawn",
        }
        if status not in allowed_statuses:
            raise HTTPException(
                status_code=422,
                detail="Invalid answer status.",
            )
        statement = statement.where(Answer.status == status)

    result = await db.execute(
        statement
        .order_by(Answer.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    return list(result.scalars().all())


async def withdraw_answer(
    db: AsyncSession,
    teacher_user_id: UUID,
    answer_id: UUID,
) -> Answer:
    await _require_active_user(db, teacher_user_id)
    await _require_answer_permission(db, teacher_user_id)

    async with _atomic(db):
        result = await db.execute(
            select(Answer)
            .where(
                Answer.id == answer_id,
                Answer.teacher_user_id == teacher_user_id,
            )
            .with_for_update()
        )
        answer = result.scalar_one_or_none()

        if answer is None:
            raise HTTPException(
                status_code=404,
                detail="Answer not found.",
            )

        if answer.status != "submitted":
            raise HTTPException(
                status_code=409,
                detail="Only submitted answers can be withdrawn.",
            )

        answer.status = "withdrawn"
        await db.flush()

    await db.refresh(answer)
    return answer


async def rate_accepted_answer(
    db: AsyncSession,
    rater_user_id: UUID,
    answer_id: UUID,
    rating: int,
    comment: str | None = None,
) -> AnswerRating:
    await _require_active_user(db, rater_user_id)

    if not 1 <= rating <= 5:
        raise HTTPException(
            status_code=422,
            detail="Rating must be between 1 and 5.",
        )

    if comment is not None:
        comment = comment.strip()
        if len(comment) > 1000:
            raise HTTPException(
                status_code=422,
                detail="Rating comment cannot exceed 1000 characters.",
            )

    async with _atomic(db):
        result = await db.execute(
            select(Answer)
            .join(
                StudentQuestion,
                StudentQuestion.id == Answer.question_id,
            )
            .where(Answer.id == answer_id)
            .with_for_update()
        )
        answer = result.scalar_one_or_none()

        if answer is None:
            raise HTTPException(
                status_code=404,
                detail="Answer not found.",
            )

        question_result = await db.execute(
            select(StudentQuestion).where(
                StudentQuestion.id == answer.question_id
            )
        )
        question = question_result.scalar_one()

        if question.asker_user_id != rater_user_id:
            raise HTTPException(
                status_code=403,
                detail="Only the question author can rate this answer.",
            )

        if answer.teacher_user_id == rater_user_id:
            raise HTTPException(
                status_code=403,
                detail="You cannot rate your own answer.",
            )

        if answer.status != "accepted":
            raise HTTPException(
                status_code=409,
                detail="Only accepted answers can be rated.",
            )

        existing = await db.execute(
            select(AnswerRating).where(
                AnswerRating.answer_id == answer_id,
                AnswerRating.rater_user_id == rater_user_id,
            )
        )

        if existing.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=409,
                detail="ALREADY_RATED",
            )

        rating_record = AnswerRating(
            answer_id=answer_id,
            rater_user_id=rater_user_id,
            rating=rating,
            comment=comment or None,
        )
        db.add(rating_record)

        try:
            await db.flush()
        except IntegrityError as exc:
            raise HTTPException(
                status_code=409,
                detail="ALREADY_RATED",
            ) from exc

    await db.refresh(rating_record)
    return rating_record
