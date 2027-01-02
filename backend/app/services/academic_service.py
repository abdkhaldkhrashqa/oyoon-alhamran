from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.curriculum import Curriculum
from app.models.grade import Grade
from app.models.track import Track
from app.models.subject import Subject
from app.models.grade_subject import GradeSubject
from app.models.track_subject import TrackSubject
from app.models.student_profile import StudentProfile
from app.models.student_subject import StudentSubject
from app.models.track_exam_subject import TrackExamSubject
from app.models.track_exam_subject_group import TrackExamSubjectGroup


async def get_curricula(
    db: AsyncSession,
    country_code: str | None = None,
) -> list[Curriculum]:
    query = select(Curriculum).where(Curriculum.is_active.is_(True))

    if country_code:
        query = query.where(
            Curriculum.country_code == country_code.upper()
        )

    result = await db.execute(
        query.order_by(Curriculum.country_code, Curriculum.name_ar)
    )
    return list(result.scalars().all())


async def get_grades(
    db: AsyncSession,
    curriculum_id: UUID,
) -> list[Grade]:
    result = await db.execute(
        select(Grade)
        .where(
            Grade.curriculum_id == curriculum_id,
            Grade.is_active.is_(True),
        )
        .order_by(Grade.sort_order)
    )
    return list(result.scalars().all())


async def get_tracks(
    db: AsyncSession,
    grade_id: UUID,
) -> list[Track]:
    result = await db.execute(
        select(Track)
        .where(
            Track.grade_id == grade_id,
            Track.is_active.is_(True),
        )
        .order_by(Track.name_ar)
    )
    return list(result.scalars().all())


async def get_grade_subject_options(
    db: AsyncSession,
    grade_id: UUID,
    track_id: UUID | None = None,
) -> list[dict]:
    if track_id is None:
        query = (
            select(
                GradeSubject.id.label("grade_subject_id"),
                Subject.id.label("subject_id"),
                Subject.code,
                Subject.name_ar,
                Subject.name_en,
            )
            .join(Subject, Subject.id == GradeSubject.subject_id)
            .where(
                GradeSubject.grade_id == grade_id,
                Subject.is_active.is_(True),
            )
            .order_by(Subject.name_ar)
        )
    else:
        query = (
            select(
                GradeSubject.id.label("grade_subject_id"),
                Subject.id.label("subject_id"),
                Subject.code,
                Subject.name_ar,
                Subject.name_en,
                TrackExamSubject.exam_type.label("exam_type"),
                TrackExamSubject.group_id.label("exam_group_id"),
                TrackExamSubjectGroup.code.label("exam_group_code"),
                TrackExamSubjectGroup.name_ar.label("exam_group_name_ar"),
                TrackExamSubjectGroup.name_en.label("exam_group_name_en"),
                TrackExamSubjectGroup.selection_count.label(
                    "exam_group_selection_count"
                ),
            )
            .join(
                TrackSubject,
                TrackSubject.grade_subject_id == GradeSubject.id,
            )
            .join(Subject, Subject.id == GradeSubject.subject_id)
            .outerjoin(
                TrackExamSubject,
                (TrackExamSubject.track_id == TrackSubject.track_id)
                & (TrackExamSubject.track_subject_id == TrackSubject.id),
            )
            .outerjoin(
                TrackExamSubjectGroup,
                TrackExamSubjectGroup.id == TrackExamSubject.group_id,
            )
            .where(
                TrackSubject.track_id == track_id,
                TrackSubject.grade_id == grade_id,
                Subject.is_active.is_(True),
            )
            .order_by(Subject.name_ar)
        )

    result = await db.execute(query)
    return [dict(row) for row in result.mappings().all()]

async def get_academic_profile(
    db: AsyncSession,
    user_id: UUID,
) -> dict | None:
    result = await db.execute(
        select(StudentProfile).where(
            StudentProfile.user_id == user_id
        )
    )
    profile = result.scalar_one_or_none()

    if profile is None:
        return None

    subjects_result = await db.execute(
        select(StudentSubject.grade_subject_id).where(
            StudentSubject.student_profile_id == profile.id
        )
    )

    return {
        "date_of_birth": profile.date_of_birth,
        "country_code": profile.country_code,
        "city": profile.city,
        "curriculum_id": profile.curriculum_id,
        "grade_id": profile.grade_id,
        "track_id": profile.track_id,
        "academic_year": profile.academic_year,
        "grade_subject_ids": list(subjects_result.scalars().all()),
        "created_at": profile.created_at,
        "updated_at": profile.updated_at,
    }


async def _validate_subject_selection(
    db: AsyncSession,
    grade_id: UUID,
    track_id: UUID | None,
    selected_ids: set[UUID],
) -> None:
    if track_id is None:
        result = await db.execute(
            select(GradeSubject.id).where(
                GradeSubject.grade_id == grade_id
            )
        )
        available_ids = set(result.scalars().all())

        if not selected_ids.issubset(available_ids):
            raise ValueError(
                "One or more selected subjects are not available for this grade."
            )
        return

    track_result = await db.execute(
        select(TrackSubject.id, TrackSubject.grade_subject_id)
        .where(
            TrackSubject.track_id == track_id,
            TrackSubject.grade_id == grade_id,
        )
    )
    track_rows = track_result.all()
    available_ids = {row.grade_subject_id for row in track_rows}

    if not selected_ids.issubset(available_ids):
        raise ValueError(
            "One or more selected subjects are not available for this track."
        )

    exam_result = await db.execute(
        select(
            TrackExamSubject.track_subject_id,
            TrackExamSubject.exam_type,
            TrackExamSubject.group_id,
        ).where(TrackExamSubject.track_id == track_id)
    )
    exam_rows = exam_result.all()

    if not exam_rows:
        return

    grade_subject_by_track_subject = {
        row.id: row.grade_subject_id for row in track_rows
    }

    required_ids = {
        grade_subject_by_track_subject[row.track_subject_id]
        for row in exam_rows
        if row.exam_type == "required"
    }

    if not required_ids.issubset(selected_ids):
        raise ValueError(
            "All required examination subjects must be selected."
        )

    groups_result = await db.execute(
        select(
            TrackExamSubjectGroup.id,
            TrackExamSubjectGroup.selection_count,
        ).where(
            TrackExamSubjectGroup.track_id == track_id
        )
    )
    groups = {
        row.id: row.selection_count
        for row in groups_result.all()
    }

    choice_ids_by_group: dict[UUID, set[UUID]] = {}

    for row in exam_rows:
        if row.exam_type != "choice" or row.group_id is None:
            continue

        grade_subject_id = grade_subject_by_track_subject[
            row.track_subject_id
        ]
        choice_ids_by_group.setdefault(row.group_id, set()).add(
            grade_subject_id
        )

    for group_id, choice_ids in choice_ids_by_group.items():
        selected_count = len(selected_ids.intersection(choice_ids))
        required_count = groups.get(group_id)

        if required_count is None or selected_count != required_count:
            raise ValueError(
                "The selected subjects do not satisfy the examination choice requirements."
            )




async def save_academic_profile(
    db: AsyncSession,
    user_id: UUID,
    updates: dict,
) -> dict:
    curriculum_id = updates["curriculum_id"]
    grade_id = updates["grade_id"]
    track_id = updates.get("track_id")
    selected_ids = set(updates.get("grade_subject_ids", []))

    curriculum_result = await db.execute(
        select(Curriculum).where(
            Curriculum.id == curriculum_id,
            Curriculum.is_active.is_(True),
        )
    )
    curriculum = curriculum_result.scalar_one_or_none()

    if curriculum is None:
        raise ValueError("Selected curriculum is not available.")

    if curriculum.country_code != updates["country_code"]:
        raise ValueError(
            "Country code does not match the selected curriculum."
        )

    grade_result = await db.execute(
        select(Grade).where(
            Grade.id == grade_id,
            Grade.curriculum_id == curriculum_id,
            Grade.is_active.is_(True),
        )
    )
    if grade_result.scalar_one_or_none() is None:
        raise ValueError(
            "Selected grade does not belong to the selected curriculum."
        )

    active_tracks_result = await db.execute(
        select(Track.id).where(
            Track.grade_id == grade_id,
            Track.is_active.is_(True),
        )
    )
    active_track_ids = active_tracks_result.scalars().all()

    if active_track_ids and track_id is None:
        raise ValueError("A track must be selected for this grade.")

    if not active_track_ids and track_id is not None:
        raise ValueError("This grade does not have an available track.")

    if track_id is not None:
        track_result = await db.execute(
            select(Track).where(
                Track.id == track_id,
                Track.grade_id == grade_id,
                Track.is_active.is_(True),
            )
        )
        if track_result.scalar_one_or_none() is None:
            raise ValueError(
                "Selected track is not available for this grade."
            )

    await _validate_subject_selection(
        db,
        grade_id,
        track_id,
        selected_ids,
    )

    profile_result = await db.execute(
        select(StudentProfile)
        .where(StudentProfile.user_id == user_id)
        .with_for_update()
    )
    profile = profile_result.scalar_one_or_none()

    try:
        if profile is None:
            profile = StudentProfile(
                user_id=user_id,
                date_of_birth=updates.get("date_of_birth"),
                country_code=updates["country_code"],
                city=updates.get("city"),
                curriculum_id=curriculum_id,
                grade_id=grade_id,
                track_id=track_id,
                academic_year=updates["academic_year"],
            )
            db.add(profile)
            await db.flush()
        else:
            await db.execute(
                delete(StudentSubject).where(
                    StudentSubject.student_profile_id == profile.id
                )
            )

            profile.date_of_birth = updates.get("date_of_birth")
            profile.country_code = updates["country_code"]
            profile.city = updates.get("city")
            profile.curriculum_id = curriculum_id
            profile.grade_id = grade_id
            profile.track_id = track_id
            profile.academic_year = updates["academic_year"]

            await db.flush()

        for grade_subject_id in selected_ids:
            db.add(
                StudentSubject(
                    student_profile_id=profile.id,
                    grade_id=grade_id,
                    grade_subject_id=grade_subject_id,
                )
            )

        await db.commit()
        await db.refresh(profile)

    except IntegrityError as exc:
        await db.rollback()
        raise ValueError(
            "Academic profile could not be saved. Please verify the selected data."
        ) from exc
    except Exception:
        await db.rollback()
        raise

    return await get_academic_profile(db, user_id)




