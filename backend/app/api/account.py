from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_active_user
from app.db.session import get_db

from app.schemas.account import (
    ProfileUpdate,
    UsernameUpdate,
    PreferencesUpdate,
    ConsentCreate,
    ProfileResponse,
    ConsentResponse,
)

from app.services.profile_service import (
    get_user_profile,
    update_user_profile,
    change_username,
)

from app.services.preference_service import (
    get_user_preferences,
    update_user_preferences,
)

from app.services.consent_service import (
    grant_consent,
    revoke_consent,
    get_user_consents,
)


router = APIRouter(prefix="/account", tags=["Account"])


def get_user_id(current_user: dict) -> UUID:
    return UUID(str(current_user["id"]))


@router.get("/profile", response_model=ProfileResponse)
async def read_profile(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    profile = await get_user_profile(db, get_user_id(current_user))

    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found.")

    return profile


@router.patch("/profile", response_model=ProfileResponse)
async def edit_profile(
    updates: ProfileUpdate,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await update_user_profile(
            db,
            get_user_id(current_user),
            **updates.model_dump(exclude_unset=True),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/username", response_model=ProfileResponse)
async def edit_username(
    payload: UsernameUpdate,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await change_username(
            db,
            get_user_id(current_user),
            payload.username,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/preferences")
async def read_preferences(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_user_preferences(db, get_user_id(current_user))


@router.patch("/preferences")
async def edit_preferences(
    updates: PreferencesUpdate,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        record = await update_user_preferences(
            db,
            get_user_id(current_user),
            updates.root,
        )
        return record.preferences
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/consents", response_model=list[ConsentResponse])
async def read_consents(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_user_consents(db, get_user_id(current_user))


@router.post("/consents", response_model=ConsentResponse)
async def create_consent(
    payload: ConsentCreate,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await grant_consent(
            db,
            get_user_id(current_user),
            payload.document_type,
            payload.document_version,
            payload.source,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/consents/revoke", response_model=ConsentResponse)
async def cancel_consent(
    payload: ConsentCreate,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await revoke_consent(
            db,
            get_user_id(current_user),
            payload.document_type,
            payload.document_version,
            payload.source,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc