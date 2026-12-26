from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class QuestionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_label: str = Field(min_length=1, max_length=200)
    language_code: str = Field(min_length=1, max_length=10)
    body: str = Field(min_length=10, max_length=4000)

    @field_validator("subject_label", "language_code", "body")
    @classmethod
    def strip_values(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty.")
        return value


class QuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    asker_user_id: UUID
    subject_label: str
    language_code: str
    body: str
    status: Literal["open", "answered", "closed"]
    created_at: datetime


class TeacherQuestionResponse(BaseModel):
    id: UUID
    subject_label: str
    language_code: str
    body: str
    status: Literal["open", "answered", "closed"]
    created_at: datetime


class TeacherPublicProfile(BaseModel):
    user_id: UUID
    display_name: str | None
    username: str
    specialization: str | None


class AcceptedAnswerResponse(BaseModel):
    id: UUID
    teacher: TeacherPublicProfile
    body: str
    external_video_url: str | None
    created_at: datetime
    rating_average: float | None
    rating_count: int


class QuestionDetailResponse(BaseModel):
    id: UUID
    subject_label: str
    language_code: str
    body: str
    status: Literal["open", "answered", "closed"]
    created_at: datetime
    answers: list[AcceptedAnswerResponse]


class AnswerCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: str = Field(min_length=10, max_length=8000)
    external_video_url: str | None = Field(default=None, max_length=2048)

    @field_validator("body")
    @classmethod
    def strip_body(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Answer body cannot be empty.")
        return value

    @field_validator("external_video_url")
    @classmethod
    def validate_video_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value.startswith("https://"):
            raise ValueError("External video URL must start with https://.")
        return value


class AnswerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    question_id: UUID
    teacher_user_id: UUID
    body: str
    external_video_url: str | None
    status: Literal["submitted", "accepted", "rejected", "withdrawn"]
    reviewed_by_user_id: UUID | None
    reviewed_at: datetime | None
    review_note: str | None
    created_at: datetime


class RatingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)

    @field_validator("comment")
    @classmethod
    def strip_comment(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class RatingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    answer_id: UUID
    rater_user_id: UUID
    rating: int
    comment: str | None
    created_at: datetime


class ReviewAccept(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str | None = Field(default=None, max_length=1000)


class ReviewReject(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=1000)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("A rejection reason is required.")
        return value


class PointsAdjust(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    delta: int = Field(ge=-100000, le=100000)
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("delta")
    @classmethod
    def validate_delta(cls, value: int) -> int:
        if value == 0:
            raise ValueError("Delta cannot be zero.")
        return value

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 5:
            raise ValueError("Reason must contain at least 5 characters.")
        return value


class PointsLedgerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    delta: int
    reason_code: str
    ref_type: str | None
    ref_id: UUID | None
    idempotency_key: str
    created_by_user_id: UUID | None
    note: str | None
    created_at: datetime


class MyPointsResponse(BaseModel):
    label: Literal["points"] = "points"
    balance: int
    entries: list[PointsLedgerResponse]


class TeacherSummaryResponse(BaseModel):
    user_id: UUID
    display_name: str | None
    username: str
    specialization: str | None
    accepted_answers_count: int
    rating_average: float | None
    rating_count: int
