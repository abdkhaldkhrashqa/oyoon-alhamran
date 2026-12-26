from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.plan import Plan
from app.models.plan_limit import PlanLimit
from app.models.subscription import Subscription


LIMIT_KEYS = {
    "ai_messages",
    "file_uploads",
    "max_file_size_bytes",
    "quiz_generations",
    "study_spaces",
}


@dataclass(frozen=True)
class EffectivePlan:
    plan: Plan
    subscription: Subscription | None


@dataclass(frozen=True)
class Entitlement:
    limit_key: str
    limit: int
    period: str
    used: int | None
    resets_at: datetime | None


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def normalize_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def period_window(
    period: str,
    now: datetime | None = None,
) -> tuple[datetime | None, datetime | None]:
    current = normalize_utc(now or utc_now())

    if period == "day":
        start = current.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )
        return start, start + timedelta(days=1)

    if period == "month":
        start = current.replace(
            day=1,
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )

        if start.month == 12:
            end = start.replace(
                year=start.year + 1,
                month=1,
            )
        else:
            end = start.replace(
                month=start.month + 1,
            )

        return start, end

    if period in {"lifetime", "none"}:
        return None, None

    raise ValueError(f"Unsupported billing period: {period}")


class EntitlementService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_effective_plan(
        self,
        user_id: UUID,
        now: datetime | None = None,
    ) -> EffectivePlan:
        current = normalize_utc(now or utc_now())

        subscription_result = await self.db.execute(
            select(Subscription)
            .where(
                Subscription.user_id == user_id,
                Subscription.status == "active",
                Subscription.started_at <= current,
                (
                    (Subscription.ends_at.is_(None))
                    | (Subscription.ends_at > current)
                ),
            )
            .order_by(Subscription.started_at.desc())
            .limit(1)
        )

        subscription = subscription_result.scalar_one_or_none()

        if subscription is not None:
            plan_result = await self.db.execute(
                select(Plan).where(
                    Plan.id == subscription.plan_id,
                )
            )

            plan = plan_result.scalar_one_or_none()

            if plan is not None:
                return EffectivePlan(
                    plan=plan,
                    subscription=subscription,
                )

        free_result = await self.db.execute(
            select(Plan).where(
                Plan.code == "free",
                Plan.is_active.is_(True),
            )
        )

        free_plan = free_result.scalar_one_or_none()

        if free_plan is None:
            raise RuntimeError(
                "Active free plan is not configured."
            )

        return EffectivePlan(
            plan=free_plan,
            subscription=None,
        )

    async def get_limits(
        self,
        user_id: UUID,
        now: datetime | None = None,
    ) -> dict[str, Entitlement]:
        current = normalize_utc(now or utc_now())

        effective = await self.get_effective_plan(
            user_id,
            current,
        )

        result = await self.db.execute(
            select(PlanLimit).where(
                PlanLimit.plan_id == effective.plan.id
            )
        )

        limits = {}

        for row in result.scalars():
            if row.limit_key not in LIMIT_KEYS:
                continue

            _, period_end = period_window(
                row.period,
                current,
            )

            limits[row.limit_key] = Entitlement(
                limit_key=row.limit_key,
                limit=row.limit_value,
                period=row.period,
                used=None,
                resets_at=period_end,
            )

        return limits

    async def require(
        self,
        user_id: UUID,
        limit_key: str,
        used: int,
        amount: int = 1,
        now: datetime | None = None,
    ) -> Entitlement:
        if limit_key not in LIMIT_KEYS:
            raise ValueError(
                f"Unknown entitlement: {limit_key}"
            )

        if amount < 1:
            raise ValueError(
                "amount must be greater than zero"
            )

        if used < 0:
            raise ValueError(
                "used cannot be negative"
            )

        limits = await self.get_limits(
            user_id,
            now,
        )

        entitlement = limits.get(limit_key)

        if entitlement is None:
            raise RuntimeError(
                f"Limit '{limit_key}' is not configured "
                "for this plan."
            )

        updated = Entitlement(
            limit_key=entitlement.limit_key,
            limit=entitlement.limit,
            period=entitlement.period,
            used=used,
            resets_at=entitlement.resets_at,
        )

        if used + amount > entitlement.limit:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "PLAN_LIMIT_EXCEEDED",
                    "message": (
                        "Your plan usage limit has been reached."
                    ),
                    "details": {
                        "limit_key": limit_key,
                        "limit": entitlement.limit,
                        "used": used,
                        "period": entitlement.period,
                        "resets_at": (
                            entitlement.resets_at.isoformat()
                            if entitlement.resets_at
                            else None
                        ),
                    },
                },
            )

        return updated