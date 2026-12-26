from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.language import Language
from app.models.student_question import StudentQuestion
from app.models.answer import Answer
from app.models.answer_rating import AnswerRating
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.teacher_profile import TeacherProfile


@asynccontextmanager
async def _atomic(db: AsyncSession):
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


def _validate_pagination(limit: int, offset: int) -> None:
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


async def create_question(
    db: AsyncSession,
    asker_user_id: UUID,
    subject_label: str,
    language_code: str,
    body: str,
) -> StudentQuestion:

    await _require_active_user(db, asker_user_id)

    subject_label = subject_label.strip()
    body = body.strip()
    language_code = language_code.strip()

    if not subject_label or len(subject_label) > 200:
        raise HTTPException(
            status_code=400,
            detail="Subject label must contain 1 to 200 characters.",
        )

    if not 10 <= len(body) <= 4000:
        raise HTTPException(
            status_code=400,
            detail="Question body must contain 10 to 4000 characters.",
        )

    result = await db.execute(
        select(Language).where(
            Language.code == language_code,
            Language.enabled.is_(True),
        )
    )

    if result.scalar_one_or_none() is None:
        raise HTTPException(
            status_code=422,
            detail="The selected language is not enabled.",
        )

    async with _atomic(db):
        question = StudentQuestion(
            asker_user_id=asker_user_id,
            subject_label=subject_label,
            language_code=language_code,
            body=body,
            status="open",
        )
        db.add(question)
        await db.flush()

    await db.refresh(question)
    return question


async def list_my_questions(
    db: AsyncSession,
    asker_user_id: UUID,
    limit: int = 50,
    offset: int = 0,
) -> list[StudentQuestion]:

    _validate_pagination(limit, offset)
    await _require_active_user(db, asker_user_id)

    result = await db.execute(
        select(StudentQuestion)
        .where(StudentQuestion.asker_user_id == asker_user_id)
        .order_by(StudentQuestion.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    return list(result.scalars().all())


async def get_my_question(
    db: AsyncSession,
    question_id: UUID,
    asker_user_id: UUID,
) -> dict:

    await _require_active_user(db, asker_user_id)

    result = await db.execute(
        select(StudentQuestion).where(
            StudentQuestion.id == question_id,
            StudentQuestion.asker_user_id == asker_user_id,
        )
    )

    question = result.scalar_one_or_none()

    if question is None:
        raise HTTPException(
            status_code=404,
            detail="Question not found.",
        )

    answer_result = await db.execute(
        select(
            Answer,
            UserProfile.display_name,
            UserProfile.username,
            TeacherProfile.specialization,
            func.avg(AnswerRating.rating).label("rating_average"),
            func.count(AnswerRating.answer_id).label("rating_count"),
        )
        .join(UserProfile, UserProfile.user_id == Answer.teacher_user_id)
        .outerjoin(
            TeacherProfile,
            TeacherProfile.user_id == Answer.teacher_user_id,
        )
        .outerjoin(
            AnswerRating,
            AnswerRating.answer_id == Answer.id,
        )
        .where(
            Answer.question_id == question.id,
            Answer.status == "accepted",
        )
        .group_by(
            Answer.id,
            UserProfile.display_name,
            UserProfile.username,
            TeacherProfile.specialization,
        )
        .order_by(Answer.created_at.asc())
    )

    answers = []

    for row in answer_result.all():
        answer = row[0]
        answers.append({
            "id": answer.id,
            "teacher": {
                "user_id": answer.teacher_user_id,
                "display_name": row.display_name,
                "username": row.username,
                "specialization": row.specialization,
            },
            "body": answer.body,
            "external_video_url": answer.external_video_url,
            "created_at": answer.created_at,
            "rating_average": (
                float(row.rating_average)
                if row.rating_average is not None
                else None
            ),
            "rating_count": row.rating_count,
        })

    return {
        "id": question.id,
        "subject_label": question.subject_label,
        "language_code": question.language_code,
        "body": question.body,
        "status": question.status,
        "created_at": question.created_at,
        "answers": answers,
    }


async def close_question(
    db: AsyncSession,
    question_id: UUID,
    asker_user_id: UUID,
) -> StudentQuestion:

    await _require_active_user(db, asker_user_id)

    async with _atomic(db):
        result = await db.execute(
            select(StudentQuestion)
            .where(
                StudentQuestion.id == question_id,
                StudentQuestion.asker_user_id == asker_user_id,
            )
            .with_for_update()
        )

        question = result.scalar_one_or_none()

        if question is None:
            raise HTTPException(
                status_code=404,
                detail="Question not found.",
            )

        if question.status == "closed":
            raise HTTPException(
                status_code=409,
                detail="Question is already closed.",
            )

        question.status = "closed"
        await db.flush()

    await db.refresh(question)
    return question
