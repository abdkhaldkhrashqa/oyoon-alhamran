from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


AccountStatus = Literal[
    "active",
    "suspended",
    "restricted",
    "pending_deletion",
    "deleted",
]

DeletionRequestStatus = Literal[
    "pending",
    "processing",
    "cancelled",
    "completed",
    "rejected",
]


class AccountStatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    account_status: AccountStatus


class AccountStatusHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    old_status: str | None
    new_status: str
    actor_user_id: UUID | None
    reason_code: str | None
    details: str | None
    occurred_at: datetime


class AccountStatusChangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason_code: str = Field(min_length=1, max_length=50)
    details: str | None = Field(default=None, max_length=2000)


class AccountDeletionRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    status: DeletionRequestStatus
    requested_at: datetime
    scheduled_for: datetime | None
    cancelled_at: datetime | None
    completed_at: datetime | None
    decision_by_user_id: UUID | None = None
    decision_reason_code: str | None = None
    decision_details: str | None = None
    decided_at: datetime | None = None


class AccountDeletionDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason_code: str = Field(min_length=1, max_length=50)
    details: str | None = Field(default=None, max_length=2000)
