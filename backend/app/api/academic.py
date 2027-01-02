from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_active_user
from app.db.session import get_db
from app.schemas.academic import (
    AcademicProfileUpdate,
    AcademicProfileResponse,
    CurriculumResponse,
    GradeResponse,
    TrackResponse,
    GradeSubjectOption,
)
from app.services.academic_service import (
    get_curricula,
    get_grades,
    get_tracks,
    get_grade_subject_options,
    get_academic_profile,
    save_academic_profile,
)


router = APIRouter(prefix="/v1/academic", tags=["Academic"])


def get_user_id(current_user: dict) -> UUID:
    return UUID(str(current_user["id"]))


@router.get("/curricula", response_model=list[CurriculumResponse])
async def list_curricula(
    country_code: str | None = Query(default=None, min_length=2, max_length=2),
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_curricula(db, country_code)


@router.get(
    "/curricula/{curriculum_id}/grades",
    response_model=list[GradeResponse],
)
async def list_grades(
    curriculum_id: UUID,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_grades(db, curriculum_id)


@router.get(
    "/grades/{grade_id}/tracks",
    response_model=list[TrackResponse],
)
async def list_tracks(
    grade_id: UUID,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_tracks(db, grade_id)


@router.get(
    "/grades/{grade_id}/subjects",
    response_model=list[GradeSubjectOption],
)
async def list_grade_subjects(
    grade_id: UUID,
    track_id: UUID | None = None,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_grade_subject_options(db, grade_id, track_id)


@router.get(
    "/profile",
    response_model=AcademicProfileResponse | None,
)
async def read_academic_profile(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_academic_profile(db, get_user_id(current_user))


@router.put(
    "/profile",
    response_model=AcademicProfileResponse,
)
async def update_academic_profile(
    payload: AcademicProfileUpdate,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await save_academic_profile(
            db,
            get_user_id(current_user),
            payload.model_dump(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
