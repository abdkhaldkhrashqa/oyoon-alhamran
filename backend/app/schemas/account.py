from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    RootModel,
    constr,
    field_validator,
)
class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, max_length=100)
    preferred_language: str | None = Field(default=None, max_length=10)
    timezone: str | None = Field(default=None, max_length=64)
    avatar_key: str | None = Field(default=None, max_length=500)

    @field_validator("preferred_language")
    @classmethod
    def preferred_language_must_not_be_null(cls, value):
        if value is None:
            raise ValueError("preferred_language cannot be null.")
        return value

class UsernameUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: constr(pattern=r"^[A-Za-z0-9_]{3,30}$")


class PreferencesUpdate(RootModel[dict[str, Any]]):
    pass


class ConsentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_type: Literal["terms", "privacy_policy"]
    document_version: constr(min_length=1, max_length=30)
    source: str | None = Field(default=None, max_length=50)


class ConsentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_type: str
    document_version: str
    consent_status: str
    source: str | None
    occurred_at: datetime


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    username: str
    display_name: str | None
    preferred_language: str
    timezone: str | None
    avatar_key: str | None
    username_changed_at: datetime | None
    created_at: datetime
    updated_at: datetime