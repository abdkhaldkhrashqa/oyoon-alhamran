"""Provider abstraction. The service layer depends only on AIProvider."""

from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import settings


class AIProviderError(Exception):
    def __init__(self, code: str, status_code: int, message: str):
        super().__init__(message)
        self.code = code
        self.status_code = status_code
        self.message = message


@dataclass(frozen=True)
class AIMessage:
    role: str  # "user" or "assistant"
    content: str


@dataclass(frozen=True)
class AICompletion:
    text: str
    input_tokens: int | None
    output_tokens: int | None
    truncated: bool = False


class AIProvider(Protocol):
    name: str
    model: str

    async def complete(self, system: str, messages: list[AIMessage]) -> AICompletion: ...


class AnthropicProvider:
    name = "anthropic"
    url = "https://api.anthropic.com/v1/messages"

    def __init__(
        self,
        api_key: str,
        model: str,
        max_output_tokens: int,
        timeout_seconds: float,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self._api_key = api_key
        self.model = model
        self._max_output_tokens = max_output_tokens
        self._timeout = timeout_seconds
        self._transport = transport

    async def complete(self, system: str, messages: list[AIMessage]) -> AICompletion:
        payload = {
            "model": self.model,
            "max_tokens": self._max_output_tokens,
            "system": system,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
        }
        headers = {"x-api-key": self._api_key, "anthropic-version": "2023-06-01"}

        try:
            async with httpx.AsyncClient(
                timeout=self._timeout, transport=self._transport
            ) as client:
                response = await client.post(self.url, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise AIProviderError(
                "AI_PROVIDER_TIMEOUT", 504, "The AI service took too long to reply."
            ) from exc
        except httpx.HTTPError as exc:
            raise _unavailable() from exc

        if response.status_code != 200:
            # The upstream body is deliberately not forwarded to the client.
            raise _unavailable()

        try:
            data = response.json()
            stop_reason = data.get("stop_reason")
            text = "".join(
                block["text"] for block in data["content"] if block["type"] == "text"
            ).strip()
            usage = data.get("usage") or {}
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise invalid_response() from exc

        if stop_reason == "refusal":
            raise AIProviderError(
                "AI_REQUEST_REFUSED", 422, "The AI service could not help with this request."
            )
        if not text:
            raise invalid_response()

        return AICompletion(
            text=text,
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
            truncated=stop_reason == "max_tokens",
        )


def _unavailable() -> AIProviderError:
    return AIProviderError(
        "AI_PROVIDER_UNAVAILABLE", 502, "The AI service is temporarily unavailable."
    )


def invalid_response() -> AIProviderError:
    return AIProviderError(
        "AI_PROVIDER_INVALID_RESPONSE", 502, "The AI service returned an unusable reply."
    )


def get_ai_provider() -> AIProvider:
    """FastAPI dependency. Fails closed when AI is not configured."""
    key = settings.ai_api_key.get_secret_value() if settings.ai_api_key else ""

    if settings.ai_provider != "anthropic" or not key or not settings.ai_model:
        raise AIProviderError(
            "AI_NOT_CONFIGURED", 503, "AI features are not configured."
        )

    return AnthropicProvider(
        api_key=key,
        model=settings.ai_model,
        max_output_tokens=settings.ai_max_output_tokens,
        timeout_seconds=settings.ai_timeout_seconds,
    )
