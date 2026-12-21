import pytest
import jwt
from jwt.exceptions import PyJWTError
from app.core.jwt import verify_access_token
def test_invalid_token_is_rejected():
    with pytest.raises(PyJWTError):
        verify_access_token("not.a.valid.jwt")
def test_empty_token_is_rejected():
    with pytest.raises((PyJWTError, ValueError)):
        verify_access_token("")
def test_token_without_valid_signature_is_rejected():
    fake_token = jwt.encode(
        {"sub": "fake-user", "aud": "authenticated"},
        "test-only-fake-secret-key-32-bytes-long",
        algorithm="HS256",
    )
    with pytest.raises(PyJWTError):
        verify_access_token(fake_token)
import jwt
import httpx
from unittest.mock import Mock
def test_hs256_token_accepted_when_supabase_confirms_user(monkeypatch):
    fake_token = jwt.encode(
        {"sub": "test-user-id"},
        "test-only-secret-key-with-at-least-32-bytes",
        algorithm="HS256",
    )

    fake_response = Mock()
    fake_response.json.return_value = {
        "id": "test-user-id",
        "email": "test@example.com",
    }
    fake_response.raise_for_status.return_value = None

    def fake_get(*args, **kwargs):
        return fake_response

    monkeypatch.setattr(httpx, "get", fake_get)

    result = verify_access_token(fake_token)

    assert result["sub"] == "test-user-id"
    assert result["auth_method"] == "supabase_auth"


def test_hs256_token_rejected_when_supabase_rejects_it(monkeypatch):
    fake_token = jwt.encode(
        {"sub": "test-user-id"},
        "test-only-secret-key-with-at-least-32-bytes",
        algorithm="HS256",
    )

    def fake_get(*args, **kwargs):
        request = httpx.Request("GET", "https://example.com/auth/v1/user")
        response = httpx.Response(401, request=request)
        raise httpx.HTTPStatusError(
            "Unauthorized",
            request=request,
            response=response,
        )

    monkeypatch.setattr(httpx, "get", fake_get)

    with pytest.raises(jwt.InvalidTokenError):
        verify_access_token(fake_token)


def test_unsupported_algorithm_is_rejected():
    fake_token = jwt.encode(
        {"sub": "test-user-id"},
        "x" * 64,
        algorithm="HS384",
    )

    with pytest.raises(jwt.InvalidTokenError):
        verify_access_token(fake_token)