from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.language import Language

from app.core.security import get_active_user
from app.db.session import get_db
from app.schemas.teaching import (
    QuestionCreate,
    QuestionResponse,
    QuestionDetailResponse,
    TeacherQuestionResponse,
    AnswerCreate,
    AnswerResponse,
    RatingCreate,
    RatingResponse,
    ReviewAccept,
    ReviewReject,
    PointsAdjust,
    PointsLedgerResponse,
    MyPointsResponse,
    TeacherSummaryResponse,
)
from app.services.teaching_question_service import (
    create_question,
    list_my_questions,
    get_my_question,
    close_question,
)
from app.services.teaching_answer_service import (
    list_open_questions_for_teacher,
    submit_answer,
    list_my_answers,
    withdraw_answer,
    rate_accepted_answer,
)
from app.services.teaching_review_service import (
    list_teacher_answers_for_review,
    accept_teacher_answer,
    reject_teacher_answer,
    adjust_points,
    get_my_points,
    get_teacher_summary,
)


router = APIRouter(prefix="/v1", tags=["Teaching"])


def get_user_id(current_user: dict) -> UUID:
    return UUID(str(current_user["id"]))

@router.get("/languages")
async def read_enabled_languages(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Language)
        .where(Language.enabled.is_(True))
        .order_by(Language.name.asc())
    )

    languages = result.scalars().all()

    return [
        {
            "code": language.code,
            "name": language.name,
        }
        for language in languages
    ]
# Student question endpoints

@router.post(
    "/teacher-questions",
    response_model=QuestionResponse,
    status_code=201,
)
async def create_student_question(
    payload: QuestionCreate,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await create_question(
        db=db,
        asker_user_id=get_user_id(current_user),
        subject_label=payload.subject_label,
        language_code=payload.language_code,
        body=payload.body,
    )


@router.get(
    "/teacher-questions",
    response_model=list[QuestionResponse],
)
async def read_my_questions(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_my_questions(
        db,
        get_user_id(current_user),
        limit,
        offset,
    )


@router.get(
    "/teacher-questions/{question_id}",
    response_model=QuestionDetailResponse,
)
async def read_my_question(
    question_id: UUID,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_my_question(
        db,
        question_id,
        get_user_id(current_user),
    )


@router.post(
    "/teacher-questions/{question_id}/close",
    response_model=QuestionResponse,
)
async def close_student_question(
    question_id: UUID,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await close_question(
        db,
        question_id,
        get_user_id(current_user),
    )


@router.post(
    "/teacher-answers/{answer_id}/rating",
    response_model=RatingResponse,
    status_code=201,
)
async def rate_teacher_answer(
    answer_id: UUID,
    payload: RatingCreate,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await rate_accepted_answer(
        db,
        get_user_id(current_user),
        answer_id,
        payload.rating,
        payload.comment,
    )


# Teacher endpoints

@router.get(
    "/teacher/questions",
    response_model=list[TeacherQuestionResponse],
)
async def read_open_teacher_questions(
    language_code: str | None = Query(default=None, max_length=10),
    subject_contains: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_open_questions_for_teacher(
        db,
        get_user_id(current_user),
        language_code,
        subject_contains,
        limit,
        offset,
    )


@router.post(
    "/teacher/questions/{question_id}/answers",
    response_model=AnswerResponse,
    status_code=201,
)
async def create_teacher_answer(
    question_id: UUID,
    payload: AnswerCreate,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await submit_answer(
        db,
        get_user_id(current_user),
        question_id,
        payload.body,
        payload.external_video_url,
    )


@router.get(
    "/teacher/answers",
    response_model=list[AnswerResponse],
)
async def read_my_teacher_answers(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_my_answers(
        db,
        get_user_id(current_user),
        status,
        limit,
        offset,
    )


@router.post(
    "/teacher/answers/{answer_id}/withdraw",
    response_model=AnswerResponse,
)
async def withdraw_teacher_answer(
    answer_id: UUID,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await withdraw_answer(
        db,
        get_user_id(current_user),
        answer_id,
    )


# Administrative review endpoints

@router.get(
    "/admin/teacher-answers",
    response_model=list[AnswerResponse],
)
async def read_answers_for_review(
    status: str = Query(default="submitted"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_teacher_answers_for_review(
        db,
        get_user_id(current_user),
        status,
        limit,
        offset,
    )


@router.post(
    "/admin/teacher-answers/{answer_id}/accept",
    response_model=AnswerResponse,
)
async def accept_answer(
    answer_id: UUID,
    payload: ReviewAccept,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await accept_teacher_answer(
        db,
        get_user_id(current_user),
        answer_id,
        payload.note,
    )


@router.post(
    "/admin/teacher-answers/{answer_id}/reject",
    response_model=AnswerResponse,
)
async def reject_answer(
    answer_id: UUID,
    payload: ReviewReject,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await reject_teacher_answer(
        db,
        get_user_id(current_user),
        answer_id,
        payload.reason,
    )


# Points endpoints

@router.get(
    "/me/points",
    response_model=MyPointsResponse,
)
async def read_my_points(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_my_points(
        db,
        get_user_id(current_user),
        limit,
        offset,
    )


@router.post(
    "/admin/points/adjust",
    response_model=PointsLedgerResponse,
)
async def manually_adjust_points(
    payload: PointsAdjust,
    idempotency_key: str = Header(
        alias="Idempotency-Key",
        min_length=1,
        max_length=120,
    ),
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await adjust_points(
        db,
        get_user_id(current_user),
        payload.user_id,
        payload.delta,
        payload.reason,
        idempotency_key,
    )


# Public authenticated teacher summary

@router.get(
    "/teachers/{user_id}/summary",
    response_model=TeacherSummaryResponse,
)
async def read_teacher_summary(
    user_id: UUID,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_teacher_summary(
        db,
        get_user_id(current_user),
        user_id,
    )
