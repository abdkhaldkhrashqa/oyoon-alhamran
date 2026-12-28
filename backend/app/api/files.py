from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_active_user, require_permission
from app.db.session import get_db
from app.schemas.file import FileResponse, FileUploadResponse, FileUsageResponse
from app.services import file_service
from app.services.file_storage import FileStorage, get_file_storage

router = APIRouter(prefix="/v1", tags=["Files"])

manage_files = require_permission("files.manage")


def _user_id(current_user: dict) -> UUID:
    return UUID(current_user["id"])


def _declared_length(request: Request) -> int | None:
    value = request.headers.get("content-length", "")
    return int(value) if value.isdecimal() else None


def _download(record, content) -> StreamingResponse:
    return StreamingResponse(
        content,
        media_type=record.content_type,
        headers={
            "Content-Disposition": (
                "attachment; filename=\"download\"; "
                f"filename*=UTF-8''{quote(record.original_name, safe='')}"
            ),
            "Content-Length": str(record.size_bytes),
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post(
    "/files",
    response_model=FileUploadResponse,
    status_code=201,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/octet-stream": {
                    "schema": {"type": "string", "format": "binary"}
                }
            },
        }
    },
)
async def upload_file(
    request: Request,
    response: Response,
    filename: str = Query(min_length=1, max_length=255),
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
    storage: FileStorage = Depends(get_file_storage),
):
    """The request body is the raw file, so the size limit applies while streaming."""
    record, duplicate = await file_service.upload_file(
        db,
        storage,
        _user_id(current_user),
        filename,
        request.stream(),
        _declared_length(request),
    )
    if duplicate:
        response.status_code = 200
    return {**FileResponse.model_validate(record).model_dump(), "duplicate": duplicate}


@router.get("/files", response_model=list[FileResponse])
async def read_my_files(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await file_service.list_files(db, _user_id(current_user), limit, offset)


@router.get("/files/usage", response_model=FileUsageResponse)
async def read_my_file_usage(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await file_service.get_usage(db, _user_id(current_user))


@router.get("/files/{file_id}", response_model=FileResponse)
async def read_my_file(
    file_id: UUID,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await file_service.get_file(db, file_id, _user_id(current_user))


@router.get("/files/{file_id}/content", response_class=StreamingResponse)
async def download_my_file(
    file_id: UUID,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
    storage: FileStorage = Depends(get_file_storage),
):
    user_id = _user_id(current_user)
    return _download(*await file_service.open_file(db, storage, file_id, user_id, user_id))


@router.delete("/files/{file_id}", status_code=204)
async def delete_my_file(
    file_id: UUID,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
    storage: FileStorage = Depends(get_file_storage),
):
    user_id = _user_id(current_user)
    await file_service.delete_file(db, storage, file_id, user_id, user_id)


@router.get("/admin/users/{user_id}/files", response_model=list[FileResponse])
async def admin_read_user_files(
    user_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(manage_files),
    db: AsyncSession = Depends(get_db),
):
    return await file_service.list_files(db, user_id, limit, offset)


@router.get("/admin/files/{file_id}/content", response_class=StreamingResponse)
async def admin_download_file(
    file_id: UUID,
    current_user: dict = Depends(manage_files),
    db: AsyncSession = Depends(get_db),
    storage: FileStorage = Depends(get_file_storage),
):
    return _download(
        *await file_service.open_file(db, storage, file_id, _user_id(current_user), None)
    )


@router.delete("/admin/files/{file_id}", status_code=204)
async def admin_delete_file(
    file_id: UUID,
    current_user: dict = Depends(manage_files),
    db: AsyncSession = Depends(get_db),
    storage: FileStorage = Depends(get_file_storage),
):
    await file_service.delete_file(db, storage, file_id, _user_id(current_user), None)
