from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


ApplicationStatus = Literal[
    "draft",
    "submitted",
    "under_review",
    "approved",
    "rejected",
    "withdrawn",
]


class TeacherApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    status: ApplicationStatus
    submitted_at: datetime | None
    reviewed_at: datetime | None
    reviewed_by_user_id: UUID | None
    decision_reason: str | None
    created_at: datetime
    updated_at: datetime


class TeacherApplicationHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    application_id: UUID
    old_status: ApplicationStatus | None
    new_status: ApplicationStatus
    actor_user_id: UUID | None
    notes: str | None
    created_at: datetime


class TeacherApplicationReject(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision_reason: str = Field(min_length=1, max_length=2000)

    @field_validator("decision_reason")
    @classmethod
    def validate_decision_reason(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("A rejection reason is required.")

        return value


class TeacherApplicationApprove(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision_reason: str | None = Field(
        default=None,
        max_length=2000,
    )