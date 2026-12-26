from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


LimitKey = Literal[
    "ai_messages",
    "file_uploads",
    "max_file_size_bytes",
    "quiz_generations",
    "study_spaces",
]

BillingPeriod = Literal["day", "month", "lifetime", "none"]
BillingInterval = Literal["month", "year"]


class PlanLimitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    limit_key: LimitKey
    limit: int = Field(ge=0)
    period: BillingPeriod


class PlanTranslationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    language_code: str
    name: str
    description: str | None


class PlanResponse(BaseModel):
    id: UUID
    code: str
    is_active: bool
    sort_order: int
    price_minor: int | None
    currency: str | None
    billing_interval: BillingInterval | None
    translations: list[PlanTranslationResponse] = Field(
        default_factory=list
    )
    limits: list[PlanLimitResponse] = Field(
        default_factory=list
    )


class SubscriptionResponse(BaseModel):
    plan: PlanResponse
    subscription_id: UUID | None
    status: Literal["active", "free"]
    source: Literal["admin_grant", "payment"] | None
    started_at: datetime | None
    ends_at: datetime | None


class UsageItemResponse(BaseModel):
    limit_key: LimitKey
    used: int = Field(ge=0)
    limit: int = Field(ge=0)
    period: BillingPeriod
    resets_at: datetime | None


class UsageResponse(BaseModel):
    plan_code: str
    usage: list[UsageItemResponse] = Field(
        default_factory=list
    )


class PlanUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool | None = None
    sort_order: int | None = None
    price_minor: int | None = Field(default=None, ge=0)
    currency: str | None = Field(
        default=None,
        min_length=3,
        max_length=3,
    )
    billing_interval: BillingInterval | None = None

    @field_validator("is_active", "sort_order", mode="before")
    @classmethod
    def reject_null_required_fields(cls, value):
        if value is None:
            raise ValueError("This field cannot be null.")
        return value


class PlanLimitInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit_key: LimitKey
    limit_value: int = Field(ge=0)
    period: BillingPeriod


class PlanLimitsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limits: list[PlanLimitInput]


class SubscriptionGrant(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan_code: str = Field(min_length=1, max_length=40)
    ends_at: datetime | None = None