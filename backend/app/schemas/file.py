from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class FileResponse(BaseModel):
    """Public metadata. Deliberately has no storage key or path."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    original_name: str
    content_type: str
    size_bytes: int
    sha256: str
    created_at: datetime


class FileUploadResponse(FileResponse):
    duplicate: bool


class FileUsageResponse(BaseModel):
    plan_code: str
    uploads_used: int
    uploads_limit: int
    period: str
    resets_at: datetime | None
    max_file_size_bytes: int
    stored_files: int
    stored_bytes: int
