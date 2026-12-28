import asyncio
import json
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import insert, select

from app.main import app
from app.models.ai_request import AIRequest
from app.services.ai_provider import (
    AICompletion,
    AIMessage,
    AIProviderError,
    AnthropicProvider,
    get_ai_provider,
)
from tests.helpers.privileges import assert_table_privileges

TUTOR = "/v1/ai/tutor/messages"


class FakeProvider:
    name = "fake"
    model = "fake-model"

    def __init__(self):
        self.reply = "An explanation."
        self.error = None
        self.truncated = False
        self.calls = []

    async def complete(self, system, messages):
        self.calls.append((system, messages))
        await asyncio.sleep(0.05)
        if self.error:
            raise self.error
        return AICompletion(self.reply, 11, 7, self.truncated)


@pytest_asyncio.fixture
async def ai(api_client, make_user):
    provider = FakeProvider()
    app.dependency_overrides[get_ai_provider] = lambda: provider
    user = await make_user(["student"])
    await api_client.as_user(user)
    try:
        yield api_client, user, provider
    finally:
        app.dependency_overrides.pop(get_ai_provider, None)


async def rows(db_session, user):
    db_session.expire_all()
    result = await db_session.execute(
        select(AIRequest).where(AIRequest.user_id == user.id)
    )
    return result.scalars().all()


async def seed(db_session, user, count, status="succeeded", age=timedelta()):
    created = datetime.now(timezone.utc) - age
    await db_session.execute(
        insert(AIRequest),
        [
            {
                "id": uuid.uuid4(),
                "user_id": user.id,
                "purpose": "tutor",
                "status": status,
                "language_code": "en",
                "provider": "fake",
                "model": "fake-model",
                "created_at": created,
            }
            for _ in range(count)
        ],
    )
    await db_session.commit()


async def test_tutor_success_is_persisted_with_usage(ai, db_session):
    client, user, provider = ai
    history = [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"},
    ]

    response = await client.post(
        TUTOR, json={"message": "Explain TCP", "language": "en", "history": history}
    )

    assert response.status_code == 201, response.text
    (row,) = await rows(db_session, user)
    assert str(row.id) == response.json()["request_id"]
    assert (row.purpose, row.status) == ("tutor", "succeeded")
    assert (row.input_tokens, row.output_tokens) == (11, 7)
    assert row.completed_at is not None
    assert [m.role for m in provider.calls[0][1]] == ["user", "assistant", "user"]


@pytest.mark.parametrize(
    ("url", "body", "reply", "purpose"),
    [
        (
            "/v1/ai/language-checks",
            {"text": "He go home.", "text_language": "en"},
            {
                "corrected_text": "He goes home.",
                "issues": [
                    {"original": "go", "suggestion": "goes", "explanation": "x"}
                ],
            },
            "language_check",
        ),
        (
            "/v1/ai/whiteboard/explanations",
            {"topic": "Binary search", "language": "en"},
            {"title": "Binary search", "steps": [{"heading": "1", "content": "Sort."}]},
            "whiteboard_explain",
        ),
    ],
)
async def test_structured_features(ai, db_session, url, body, reply, purpose):
    client, user, provider = ai
    provider.reply = f"```json\n{json.dumps(reply)}\n```"

    response = await client.post(url, json=body)

    assert response.status_code == 201, response.text
    assert {k: v for k, v in response.json().items() if k != "request_id"} == reply
    (row,) = await rows(db_session, user)
    assert (row.purpose, row.status) == (purpose, "succeeded")


async def test_unusable_reply_is_recorded_as_failed(ai, db_session):
    client, user, provider = ai
    provider.reply = "not json"

    response = await client.post(
        "/v1/ai/language-checks", json={"text": "abc", "text_language": "en"}
    )

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "AI_PROVIDER_INVALID_RESPONSE"
    (row,) = await rows(db_session, user)
    assert (row.status, row.output_tokens) == ("failed", 7)


async def test_provider_failure_is_recorded_and_not_counted(ai, db_session):
    client, user, provider = ai
    await seed(db_session, user, 49)
    provider.error = AIProviderError("AI_PROVIDER_TIMEOUT", 504, "slow")

    failed = await client.post(TUTOR, json={"message": "one"})
    provider.error = None
    succeeded = await client.post(TUTOR, json={"message": "two"})

    assert failed.status_code == 504
    assert succeeded.status_code == 201, succeeded.text
    statuses = [row.status for row in await rows(db_session, user)]
    assert statuses.count("failed") == 1
    assert statuses.count("succeeded") == 50


async def test_daily_limit_blocks_before_calling_provider(ai, db_session):
    client, user, provider = ai
    await seed(db_session, user, 50)

    response = await client.post(TUTOR, json={"message": "one more"})

    assert response.status_code == 403
    detail = response.json()["detail"]
    assert detail["code"] == "PLAN_LIMIT_EXCEEDED"
    assert detail["details"]["used"] == 50
    assert provider.calls == []
    assert len(await rows(db_session, user)) == 50


async def test_old_and_stale_rows_do_not_count(ai, db_session):
    client, user, _ = ai
    await seed(db_session, user, 50, age=timedelta(days=2))
    await seed(db_session, user, 50, status="pending", age=timedelta(minutes=10))

    response = await client.post(TUTOR, json={"message": "hello"})

    assert response.status_code == 201, response.text


async def test_parallel_requests_cannot_exceed_limit(ai, db_session):
    client, user, provider = ai
    await seed(db_session, user, 49)

    responses = await asyncio.gather(
        *(client.post(TUTOR, json={"message": "race"}) for _ in range(5))
    )

    assert sorted(r.status_code for r in responses) == [201, 403, 403, 403, 403]
    assert len(provider.calls) == 1


async def test_unconfigured_ai_returns_503_without_usage(
    api_client, make_user, db_session, monkeypatch
):
    from app.core.config import settings

    monkeypatch.setattr(settings, "ai_provider", "disabled")
    user = await make_user(["student"])
    await api_client.as_user(user)

    response = await api_client.post(TUTOR, json={"message": "hello"})

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "AI_NOT_CONFIGURED"
    assert await rows(db_session, user) == []


async def test_authentication_required(api_client):
    response = await api_client.post(TUTOR, json={"message": "hello"})

    assert response.status_code == 401


@pytest.mark.parametrize(
    "body",
    [
        {"message": "   "},
        {"message": "x" * 4001},
        {"message": "hi", "language": "fr"},
        {"message": "hi", "history": [{"role": "assistant", "content": "a"}]},
        {"message": "hi", "user_id": "someone-else"},
    ],
)
async def test_invalid_input_is_rejected(ai, body):
    client, _, provider = ai

    response = await client.post(TUTOR, json=body)

    assert response.status_code == 422
    assert provider.calls == []


async def test_history_is_private(ai, db_session, make_user):
    client, user, _ = ai
    other = await make_user(["student"])
    await seed(db_session, user, 2)
    await seed(db_session, other, 3)

    response = await client.get("/v1/ai/requests")

    assert response.status_code == 200
    assert len(response.json()) == 2


def anthropic(handler):
    return AnthropicProvider("k", "m", 100, 5, transport=httpx.MockTransport(handler))


async def test_anthropic_provider_parses_reply():
    def handler(request):
        assert request.headers["x-api-key"] == "k"
        assert json.loads(request.content)["system"] == "sys"
        return httpx.Response(
            200,
            json={
                "content": [{"type": "text", "text": "ok"}],
                "stop_reason": "max_tokens",
                "usage": {"input_tokens": 3, "output_tokens": 100},
            },
        )

    result = await anthropic(handler).complete("sys", [AIMessage("user", "q")])

    assert result == AICompletion("ok", 3, 100, True)


@pytest.mark.parametrize(
    ("status", "body", "code"),
    [
        (429, {"error": "secret upstream detail"}, "AI_PROVIDER_UNAVAILABLE"),
        (200, {"unexpected": True}, "AI_PROVIDER_INVALID_RESPONSE"),
        (200, {"content": [], "stop_reason": "refusal"}, "AI_REQUEST_REFUSED"),
    ],
)
async def test_anthropic_provider_errors(status, body, code):
    provider = anthropic(lambda request: httpx.Response(status, json=body))

    with pytest.raises(AIProviderError) as caught:
        await provider.complete("s", [AIMessage("user", "q")])

    assert caught.value.code == code
    assert "secret" not in caught.value.message


async def test_app_role_cannot_delete_ai_requests(admin_conn):
    await assert_table_privileges(
        admin_conn, "oyoon_app", "ai.ai_requests", {"SELECT", "INSERT", "UPDATE"}
    )
