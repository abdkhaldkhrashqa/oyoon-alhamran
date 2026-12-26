from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_active_user, require_permission
from app.db.session import get_db
from app.models.plan import Plan
from app.models.plan_limit import PlanLimit
from app.models.plan_translation import PlanTranslation
from app.models.subscription import Subscription
from app.schemas.billing import (
    PlanLimitsUpdate,
    PlanResponse,
    PlanUpdate,
    SubscriptionGrant,
)
from app.services.billing_admin_service import (
    grant_subscription,
    list_plans,
    replace_plan_limits,
    update_plan,
)
from app.services.billing_entitlement_service import EntitlementService


router = APIRouter(prefix="/v1", tags=["Billing"])


def current_user_id(current_user: dict) -> UUID:
    return UUID(current_user["id"])


async def build_plan_response(db: AsyncSession, plan: Plan):
    translations_result = await db.execute(
        select(PlanTranslation).where(
            PlanTranslation.plan_id == plan.id
        )
    )
    limits_result = await db.execute(
        select(PlanLimit).where(
            PlanLimit.plan_id == plan.id
        )
    )

    return {
        "id": plan.id,
        "code": plan.code,
        "is_active": plan.is_active,
        "sort_order": plan.sort_order,
        "price_minor": plan.price_minor,
        "currency": plan.currency,
        "billing_interval": plan.billing_interval,
        "translations": translations_result.scalars().all(),
        "limits": [
            {
                "limit_key": item.limit_key,
                "limit": item.limit_value,
                "period": item.period,
            }
            for item in limits_result.scalars()
        ],
    }


@router.get("/me/subscription")
async def get_my_subscription(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = current_user_id(current_user)
    service = EntitlementService(db)

    effective = await service.get_effective_plan(user_id)
    plan_data = await build_plan_response(db, effective.plan)
    subscription = effective.subscription

    return {
        "plan": plan_data,
        "subscription_id": subscription.id if subscription else None,
        "status": "active" if subscription else "free",
        "source": subscription.source if subscription else None,
        "started_at": subscription.started_at if subscription else None,
        "ends_at": subscription.ends_at if subscription else None,
    }


@router.get("/me/usage")
async def get_my_usage(
    current_user: dict = Depends(get_active_user),
    db: AsyncSession = Depends(get_db),
):
    raise HTTPException(
        status_code=503,
        detail={
            "code": "USAGE_SOURCES_UNAVAILABLE",
            "message": "Usage reporting is not available yet.",
            "missing_sources": [
                "ai.ai_requests",
                "private_files",
                "standard_assessments",
                "study_spaces",
            ],
        },
    )

@router.get(
    "/admin/plans",
    dependencies=[Depends(require_permission("billing.manage"))],
)
async def admin_list_plans(
    db: AsyncSession = Depends(get_db),
):
    return await list_plans(db)


@router.patch(
    "/admin/plans/{code}",
    dependencies=[Depends(require_permission("billing.manage"))],
)
async def admin_update_plan(
    code: str,
    updates: PlanUpdate,
    db: AsyncSession = Depends(get_db),
):
    return await update_plan(
        db,
        code,
        updates.model_dump(exclude_unset=True),
    )


@router.put(
    "/admin/plans/{code}/limits",
    dependencies=[Depends(require_permission("billing.manage"))],
)
async def admin_replace_plan_limits(
    code: str,
    payload: PlanLimitsUpdate,
    db: AsyncSession = Depends(get_db),
):
    limits = [
        item.model_dump()
        for item in payload.limits
    ]

    return await replace_plan_limits(
        db,
        code,
        limits,
    )


@router.post(
    "/admin/users/{user_id}/subscription",
    dependencies=[Depends(require_permission("billing.manage"))],
)
async def admin_grant_subscription(
    user_id: UUID,
    payload: SubscriptionGrant,
    db: AsyncSession = Depends(get_db),
):
    subscription = await grant_subscription(
        db=db,
        user_id=user_id,
        plan_code=payload.plan_code,
        ends_at=payload.ends_at,
    )

    return {
        "id": subscription.id,
        "user_id": subscription.user_id,
        "plan_id": subscription.plan_id,
        "status": subscription.status,
        "source": subscription.source,
        "started_at": subscription.started_at,
        "ends_at": subscription.ends_at,
    }
