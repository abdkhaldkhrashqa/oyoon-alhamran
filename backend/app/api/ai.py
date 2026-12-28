from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_active_user
from app.db.session import get_db
from app.schemas.ai import (
    AIRequestResponse,
    LanguageCheckCreate,
    LanguageCheckReply,
    TutorMessageCreate,
    TutorReply,
    WhiteboardCreate,
    WhiteboardReply,
)
from app.services import ai_service
from app.services.ai_provider import AIProvider, get_ai_provider

router = APIRouter(prefix="/v1/ai", tags=["AI"])


@router.post("/tutor/messages", response_model=TutorReply, status_code=201)
async def post_tutor_message(
    payload: TutorMessageCreate,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
    provider: AIProvider = Depends(get_ai_provider),
):
    return await ai_service.tutor_reply(db, provider, UUID(current_user["id"]), payload)


@router.post("/language-checks", response_model=LanguageCheckReply, status_code=201)
async def post_language_check(
    payload: LanguageCheckCreate,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
    provider: AIProvider = Depends(get_ai_provider),
):
    return await ai_service.check_language(db, provider, UUID(current_user["id"]), payload)


@router.post("/whiteboard/explanations", response_model=WhiteboardReply, status_code=201)
async def post_whiteboard_explanation(
    payload: WhiteboardCreate,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
    provider: AIProvider = Depends(get_ai_provider),
):
    return await ai_service.explain_on_whiteboard(
        db, provider, UUID(current_user["id"]), payload
    )


@router.get("/requests", response_model=list[AIRequestResponse])
async def read_my_ai_requests(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await ai_service.list_ai_requests(db, UUID(current_user["id"]), limit, offset)
