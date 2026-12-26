import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models.plan import Plan
from app.models.subscription import Subscription
from app.services.billing_admin_service import grant_subscription
from app.services.billing_entitlement_service import EntitlementService


@pytest.mark.asyncio
async def test_subscription_grant_replaces_previous_active_subscription(
    make_user,
    db_session,
):
    user = await make_user(["student"])

    plans = (
        await db_session.execute(
            select(Plan).where(
                Plan.code.in_(["free", "basic"])
            )
        )
    ).scalars().all()

    basic = next(plan for plan in plans if plan.code == "basic")
    basic_id = basic.id
    original_is_active = basic.is_active

    assert original_is_active is False

    try:
        await db_session.execute(
            Plan.__table__.update()
            .where(Plan.id == basic_id)
            .values(is_active=True)
        )
        await db_session.commit()

        first = await grant_subscription(
            db_session,
            user.id,
            "basic",
        )

        second = await grant_subscription(
            db_session,
            user.id,
            "basic",
            datetime.now(timezone.utc) + timedelta(days=30),
        )

        result = await db_session.execute(
            select(Subscription).where(
                Subscription.user_id == user.id
            )
        )
        subscriptions = result.scalars().all()

        assert len(subscriptions) == 2
        assert first.status == "expired"
        assert second.status == "active"
        assert second.source == "admin_grant"

        effective = await EntitlementService(
            db_session
        ).get_effective_plan(user.id)

        assert effective.plan.code == "basic"
        assert effective.subscription.id == second.id

    finally:
        await db_session.rollback()

        await db_session.execute(
            Plan.__table__.update()
            .where(Plan.id == basic_id)
            .values(is_active=original_is_active)
        )
        await db_session.commit()
@pytest.mark.asyncio
async def test_billing_admin_api_permissions_and_plan_limits(
    api_client,
    make_user,
    admin_conn,
):
    from sqlalchemy import delete, update

    from app.models.plan import Plan
    from app.models.plan_limit import PlanLimit

    admin = await make_user(["admin"])
    student = await make_user(["student"])
    subscriber = await make_user(["student"])

    basic = (
        await admin_conn.execute(
            select(Plan).where(Plan.code == "basic")
        )
    ).scalar_one()

    try:
        await api_client.as_user(student)

        forbidden = await api_client.get("/v1/admin/plans")
        assert forbidden.status_code == 403

        await api_client.as_user(admin)

        plans_response = await api_client.get("/v1/admin/plans")
        assert plans_response.status_code == 200, plans_response.text

        await admin_conn.execute(
            update(Plan)
            .where(Plan.id == basic)
            .values(is_active=True)
        )
        await admin_conn.commit()

        limits_response = await api_client.put(
            "/v1/admin/plans/basic/limits",
            json={
                "limits": [
                    {
                        "limit_key": "ai_messages",
                        "limit_value": 3,
                        "period": "day",
                    },
                    {
                        "limit_key": "study_spaces",
                        "limit_value": 5,
                        "period": "lifetime",
                    },
                ]
            },
        )
        assert limits_response.status_code == 200, limits_response.text

        grant_response = await api_client.post(
            f"/v1/admin/users/{subscriber.id}/subscription",
            json={"plan_code": "basic"},
        )
        assert grant_response.status_code == 200, grant_response.text
        assert grant_response.json()["source"] == "admin_grant"

        invalid_response = await api_client.put(
            "/v1/admin/plans/basic/limits",
            json={
                "limits": [
                    {
                        "limit_key": "unknown_limit",
                        "limit_value": 1,
                        "period": "day",
                    }
                ]
            },
        )
        assert invalid_response.status_code == 422

    finally:
        await admin_conn.execute(
            delete(PlanLimit).where(
                PlanLimit.plan_id == basic
            )
        )
        await admin_conn.execute(
            update(Plan).where(
                Plan.id == basic
            ).values(is_active=False)
        )
        await admin_conn.commit()

@pytest.mark.asyncio
async def test_concurrent_subscription_grants_leave_one_active(
    make_user,
    app_engine,
):
    from sqlalchemy.ext.asyncio import async_sessionmaker

    from app.models.user import User
    from app.services.billing_admin_service import grant_subscription

    user = await make_user(["student"])

    Session = async_sessionmaker(
        app_engine,
        expire_on_commit=False,
    )

    async def grant():
        async with Session() as session:
            return await grant_subscription(
                session,
                user.id,
                "free",
            )

    results = await asyncio.gather(grant(), grant())

    async with Session() as session:
        active = (
            await session.execute(
                select(Subscription).where(
                    Subscription.user_id == user.id,
                    Subscription.status == "active",
                )
            )
        ).scalars().all()

    assert len(results) == 2
    assert len(active) == 1