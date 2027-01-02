from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select, text

from app.core.config import settings
from app.core.security import get_active_user, require_role
from app.db.session import engine, get_db
from app.models.role import Role
from app.models.user_role import UserRole
from app.models.role_permission import RolePermission
from app.models.permission import Permission
from app.services.profile_service import get_user_profile
from app.api.account import router as account_router
from app.api.teacher_applications import router as teacher_applications_router
from app.api.account_lifecycle import router as account_lifecycle_router
from app.api.teaching import router as teaching_router
from app.api.billing import router as billing_router
from app.api.ai import router as ai_router
from app.api.files import router as files_router
from app.api.academic import router as academic_router
from app.services.ai_provider import AIProviderError
from fastapi.middleware.cors import CORSMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    debug=settings.debug,
    lifespan=lifespan,

)
if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type"],
    )


app.include_router(account_router)
app.include_router(teacher_applications_router)
app.include_router(account_lifecycle_router)
app.include_router(teaching_router)
app.include_router(billing_router)
app.include_router(ai_router)
app.include_router(files_router)
app.include_router(academic_router)


@app.exception_handler(AIProviderError)
async def ai_provider_error_handler(request: Request, exc: AIProviderError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": {"code": exc.code, "message": exc.message}},
    )

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "application": settings.app_name,
    }


@app.get("/health/database")
async def database_health_check():
    async with engine.connect() as connection:
        result = await connection.execute(text("SELECT 1"))
        value = result.scalar_one()

    return {
        "status": "healthy",
        "database": "connected",
        "test": value,
    }


@app.get("/v1/me")
async def get_my_profile_and_permissions(
    current_user: dict = Depends(get_active_user),
    db=Depends(get_db),
):
    from uuid import UUID

    user_id = UUID(current_user["id"])

    profile = await get_user_profile(db, user_id)

    if profile is None:
        return JSONResponse(
            status_code=500,
            content={"detail": "User profile initialization failed."},
        )

    roles_result = await db.execute(
        select(Role.name)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(
            UserRole.user_id == user_id,
            UserRole.revoked_at.is_(None),
        )
        .order_by(Role.name)
    )
    roles = list(roles_result.scalars().all())

    permissions_result = await db.execute(
        select(Permission.name)
        .select_from(UserRole)
        .join(
            RolePermission,
            RolePermission.role_id == UserRole.role_id,
        )
        .join(
            Permission,
            Permission.id == RolePermission.permission_id,
        )
        .where(
            UserRole.user_id == user_id,
            UserRole.revoked_at.is_(None),
        )
        .distinct()
        .order_by(Permission.name)
    )
    permissions = list(permissions_result.scalars().all())

    return {
        "id": current_user["id"],
        "email": current_user.get("email"),
        "account_status": current_user["account_status"],
        "profile": {
            "user_id": str(profile.user_id),
            "username": profile.username,
            "display_name": profile.display_name,
            "preferred_language": profile.preferred_language,
            "timezone": profile.timezone,
            "avatar_key": profile.avatar_key,
            "username_changed_at": (
                profile.username_changed_at.isoformat()
                if profile.username_changed_at else None
            ),
            "created_at": (
                profile.created_at.isoformat()
                if profile.created_at else None
            ),
            "updated_at": (
                profile.updated_at.isoformat()
                if profile.updated_at else None
            ),
        },
        "roles": roles,
        "permissions": permissions,
    }


@app.get("/auth/me")
async def get_my_account(
    current_user: dict = Depends(get_active_user),
):
    return {
        "authenticated": True,
        "user": current_user,
    }


@app.get("/owner/access-check")
async def owner_access_check(
    current_user: dict = Depends(require_role("owner")),
):
    return {
        "authorized": True,
        "role": "owner",
        "user_id": current_user["id"],
    }

