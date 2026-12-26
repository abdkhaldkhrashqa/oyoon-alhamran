from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.plan import Plan
from app.models.plan_limit import PlanLimit
from app.models.plan_translation import PlanTranslation
from app.models.subscription import Subscription


VALID_LIMIT_KEYS = {
    "ai_messages",
    "file_uploads",
    "max_file_size_bytes",
    "quiz_generations",
    "study_spaces",
}

VALID_PERIODS = {"day", "month", "lifetime", "none"}


async def list_plans(db: AsyncSession):
    result = await db.execute(
        select(Plan).order_by(Plan.sort_order, Plan.code)
    )
    plans = result.scalars().all()

    response = []

    for plan in plans:
        translations_result = await db.execute(
            select(PlanTranslation).where(
                PlanTranslation.plan_id == plan.id
            )
        )
        limits_result = await db.execute(
            select(PlanLimit).where(PlanLimit.plan_id == plan.id)
        )

        response.append({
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
        })

    return response


async def update_plan(
    db: AsyncSession,
    code: str,
    updates: dict,
):
    plan_result = await db.execute(
        select(Plan)
        .where(Plan.code == code)
        .with_for_update()
    )
    plan = plan_result.scalar_one_or_none()

    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found.")

    for field, value in updates.items():
        setattr(plan, field, value)

    await db.commit()
    await db.refresh(plan)

    return plan


async def replace_plan_limits(
    db: AsyncSession,
    code: str,
    limits: list[dict],
):
    plan_result = await db.execute(
        select(Plan)
        .where(Plan.code == code)
        .with_for_update()
    )
    plan = plan_result.scalar_one_or_none()

    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found.")

    seen = set()

    for item in limits:
        key = item["limit_key"]
        period = item["period"]
        value = item["limit_value"]

        if key not in VALID_LIMIT_KEYS:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown limit key: {key}",
            )

        if period not in VALID_PERIODS:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid period: {period}",
            )

        if value < 0:
            raise HTTPException(
                status_code=422,
                detail="Limit value cannot be negative.",
            )

        if key in seen:
            raise HTTPException(
                status_code=422,
                detail=f"Duplicate limit key: {key}",
            )

        seen.add(key)

    await db.execute(
        PlanLimit.__table__.delete().where(
            PlanLimit.plan_id == plan.id
        )
    )

    if limits:
        await db.execute(
            insert(PlanLimit).values([
                {
                    "plan_id": plan.id,
                    "limit_key": item["limit_key"],
                    "limit_value": item["limit_value"],
                    "period": item["period"],
                }
                for item in limits
            ])
        )

    await db.commit()

    result = await db.execute(
        select(PlanLimit).where(PlanLimit.plan_id == plan.id)
    )

    return result.scalars().all()


async def grant_subscription(
    db: AsyncSession,
    user_id: UUID,
    plan_code: str,
    ends_at: datetime | None = None,
):
    if ends_at is not None:
        if ends_at.tzinfo is None:
            raise HTTPException(
                status_code=422,
                detail="ends_at must include a timezone.",
            )

        if ends_at <= datetime.now(timezone.utc):
            raise HTTPException(
                status_code=422,
                detail="ends_at must be in the future.",
            )

    plan_result = await db.execute(
        select(Plan)
        .where(
            Plan.code == plan_code,
            Plan.is_active.is_(True),
        )
        .with_for_update()
    )
    plan = plan_result.scalar_one_or_none()

    if plan is None:
        raise HTTPException(
            status_code=422,
            detail="Plan does not exist or is inactive.",
        )

    from app.models.user import User

    try:
        async with db.begin_nested():
            user_result = await db.execute(
                select(User.id)
                .where(User.id == user_id)
                .with_for_update()
            )

            if user_result.scalar_one_or_none() is None:
                raise HTTPException(
                    status_code=404,
                    detail="User not found.",
                )

            await db.execute(
                update(Subscription)
                .where(
                    Subscription.user_id == user_id,
                    Subscription.status == "active",
                )
                .values(status="expired")
            )

            subscription = Subscription(
                user_id=user_id,
                plan_id=plan.id,
                status="active",
                source="admin_grant",
                ends_at=ends_at,
            )

            db.add(subscription)
            await db.flush()

        await db.commit()
        await db.refresh(subscription)
        return subscription

    except Exception:
        await db.rollback()
        raise
