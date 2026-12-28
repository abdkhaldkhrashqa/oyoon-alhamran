from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

Language = Literal["ar", "en"]
Purpose = Literal["tutor", "language_check", "whiteboard_explain"]

MAX_HISTORY_CHARS = 16_000


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ChatTurn(_Input):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class TutorMessageCreate(_Input):
    message: str = Field(min_length=1, max_length=4000)
    language: Language = "ar"
    history: list[ChatTurn] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def validate_history(self):
        expected = ("user", "assistant") * (len(self.history) // 2)
        if tuple(turn.role for turn in self.history) != expected:
            raise ValueError("history must be complete user/assistant pairs")
        if sum(len(turn.content) for turn in self.history) > MAX_HISTORY_CHARS:
            raise ValueError("history is too long")
        return self


class LanguageCheckCreate(_Input):
    text: str = Field(min_length=1, max_length=6000)
    text_language: Language
    explanation_language: Language = "ar"
    focus: Literal["grammar", "writing"] = "grammar"


class WhiteboardCreate(_Input):
    topic: str = Field(min_length=3, max_length=500)
    details: str | None = Field(default=None, max_length=2000)
    language: Language = "ar"


class TutorReply(BaseModel):
    request_id: UUID
    text: str
    truncated: bool


class LanguageIssue(BaseModel):
    original: str
    suggestion: str
    explanation: str


class LanguageCheckResult(BaseModel):
    corrected_text: str
    issues: list[LanguageIssue]


class LanguageCheckReply(LanguageCheckResult):
    request_id: UUID


class WhiteboardStep(BaseModel):
    heading: str
    content: str


class WhiteboardResult(BaseModel):
    title: str
    steps: list[WhiteboardStep] = Field(min_length=1, max_length=8)


class WhiteboardReply(WhiteboardResult):
    request_id: UUID


class AIRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    purpose: Purpose
    status: Literal["pending", "succeeded", "failed"]
    language_code: str
    error_code: str | None
    created_at: datetime
    completed_at: datetime | None
