from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.security import get_active_user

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


@router.get("/profile")
async def read_profile(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    profile = await get_user_profile(db, get_user_id(current_user))

    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found.")

    return profile


@router.patch("/profile")
async def edit_profile(
    updates: dict,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        profile = await update_user_profile(
            db,
            get_user_id(current_user),
            **updates,
        )
        return profile
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/username")
async def edit_username(
    payload: dict,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    new_username = payload.get("username")

    if not isinstance(new_username, str):
        raise HTTPException(status_code=400, detail="Username is required.")

    try:
        return await change_username(
            db,
            get_user_id(current_user),
            new_username,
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
    updates: dict,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        record = await update_user_preferences(
            db,
            get_user_id(current_user),
            updates,
        )
        return record.preferences
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/consents")
async def read_consents(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_user_consents(db, get_user_id(current_user))


@router.post("/consents")
async def create_consent(
    payload: dict,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await grant_consent(
            db,
            get_user_id(current_user),
            payload.get("document_type"),
            payload.get("document_version"),
            payload.get("source"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/consents/revoke")
async def cancel_consent(
    payload: dict,
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await revoke_consent(
            db,
            get_user_id(current_user),
            payload.get("document_type"),
            payload.get("document_version"),
            payload.get("source"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc