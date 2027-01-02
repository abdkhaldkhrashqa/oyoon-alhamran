from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CurriculumResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    country_code: str
    code: str
    name_ar: str
    name_en: str
    description: str | None
    is_active: bool


class GradeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    curriculum_id: UUID
    code: str
    name_ar: str
    name_en: str
    stage: str
    sort_order: int


class TrackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    grade_id: UUID
    code: str
    name_ar: str
    name_en: str
    track_type: str
    btec_level: int | None


class SubjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name_ar: str
    name_en: str


class AcademicProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date_of_birth: date | None = None
    country_code: str = Field(min_length=2, max_length=2)
    city: str | None = Field(default=None, max_length=100)
    curriculum_id: UUID
    grade_id: UUID
    track_id: UUID | None = None
    academic_year: str = Field(min_length=4, max_length=20)
    grade_subject_ids: list[UUID] = Field(default_factory=list, max_length=30)

    @field_validator("country_code")
    @classmethod
    def normalize_country_code(cls, value: str) -> str:
        value = value.strip().upper()
        if len(value) != 2 or not value.isalpha():
            raise ValueError("Country code must contain two letters.")
        return value

    @field_validator("city")
    @classmethod
    def normalize_city(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None

    @field_validator("academic_year")
    @classmethod
    def normalize_academic_year(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Academic year is required.")
        return value

    @field_validator("grade_subject_ids")
    @classmethod
    def validate_unique_subjects(cls, value: list[UUID]) -> list[UUID]:
        if len(value) != len(set(value)):
            raise ValueError("Duplicate subjects are not allowed.")
        return value


class AcademicProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    date_of_birth: date | None
    country_code: str | None
    city: str | None
    curriculum_id: UUID | None
    grade_id: UUID | None
    track_id: UUID | None
    academic_year: str | None
    grade_subject_ids: list[UUID] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None


class GradeSubjectOption(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    grade_subject_id: UUID
    subject_id: UUID
    code: str
    name_ar: str
    name_en: str
    exam_type: str | None = None
    exam_group_id: UUID | None = None
    exam_group_code: str | None = None
    exam_group_name_ar: str | None = None
    exam_group_name_en: str | None = None
    exam_group_selection_count: int | None = None
