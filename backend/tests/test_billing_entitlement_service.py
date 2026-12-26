from datetime import datetime, timezone

import pytest

from app.services.billing_entitlement_service import period_window


def test_daily_period_window():
    now = datetime(2026, 12, 26, 17, 30, tzinfo=timezone.utc)

    start, end = period_window("day", now)

    assert start == datetime(2026, 12, 26, 0, 0, tzinfo=timezone.utc)
    assert end == datetime(2026, 12, 27, 0, 0, tzinfo=timezone.utc)


def test_monthly_period_window():
    now = datetime(2026, 12, 26, 17, 30, tzinfo=timezone.utc)

    start, end = period_window("month", now)

    assert start == datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
    assert end == datetime(2027, 1, 1, 0, 0, tzinfo=timezone.utc)


def test_monthly_period_handles_february():
    now = datetime(2027, 2, 15, 12, 0, tzinfo=timezone.utc)

    start, end = period_window("month", now)

    assert start == datetime(2027, 2, 1, 0, 0, tzinfo=timezone.utc)
    assert end == datetime(2027, 3, 1, 0, 0, tzinfo=timezone.utc)


def test_lifetime_period_has_no_reset():
    now = datetime(2026, 12, 26, tzinfo=timezone.utc)

    assert period_window("lifetime", now) == (None, None)


def test_none_period_has_no_reset():
    now = datetime(2026, 12, 26, tzinfo=timezone.utc)

    assert period_window("none", now) == (None, None)


def test_naive_datetime_is_treated_as_utc():
    now = datetime(2026, 12, 26, 17, 30)

    start, end = period_window("day", now)

    assert start == datetime(2026, 12, 26, 0, 0, tzinfo=timezone.utc)
    assert end == datetime(2026, 12, 27, 0, 0, tzinfo=timezone.utc)


def test_unsupported_period_raises_value_error():
    with pytest.raises(ValueError, match="Unsupported billing period"):
        period_window("week")
@pytest.mark.asyncio
async def test_all_free_plan_limits_enforce_exact_boundaries(
    make_user,
    db_session,
):
    from fastapi import HTTPException

    from app.services.billing_entitlement_service import EntitlementService

    user = await make_user(["student"])
    service = EntitlementService(db_session)

    limits = await service.get_limits(user.id)

    expected_keys = {
        "ai_messages",
        "file_uploads",
        "max_file_size_bytes",
        "quiz_generations",
        "study_spaces",
    }

    assert set(limits.keys()) == expected_keys

    for limit_key, entitlement in limits.items():
        limit = entitlement.limit

        if limit_key == "max_file_size_bytes":
            await service.require(
                user.id,
                limit_key,
                used=0,
                amount=limit,
            )

            with pytest.raises(HTTPException) as error:
                await service.require(
                    user.id,
                    limit_key,
                    used=0,
                    amount=limit + 1,
                )
        else:
            await service.require(
                user.id,
                limit_key,
                used=limit - 1,
                amount=1,
            )

            with pytest.raises(HTTPException) as error:
                await service.require(
                    user.id,
                    limit_key,
                    used=limit,
                    amount=1,
                )

        assert error.value.status_code == 403
        assert error.value.detail["code"] == "PLAN_LIMIT_EXCEEDED"

        details = error.value.detail["details"]
        assert details["limit_key"] == limit_key
        assert details["limit"] == limit
        assert details["period"] == entitlement.period
        assert "used" in details
        assert "resets_at" in details