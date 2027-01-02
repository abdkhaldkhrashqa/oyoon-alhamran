from functools import lru_cache

import httpx
import jwt
from jwt import PyJWKClient

from app.core.config import settings


@lru_cache
def get_jwks_client() -> PyJWKClient:
    jwks_url = (
        f"{settings.supabase_url.rstrip('/')}"
        "/auth/v1/.well-known/jwks.json"
    )
    return PyJWKClient(jwks_url)


def verify_access_token(token: str) -> dict:
    if not token:
        raise jwt.InvalidTokenError("Missing access token")

    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise jwt.InvalidTokenError("Invalid token header") from exc

    algorithm = header.get("alg")

    # New asymmetric signing keys
    if algorithm == "ES256":
        signing_key = get_jwks_client().get_signing_key_from_jwt(token)

        return jwt.decode(
            token,
            signing_key.key,
            algorithms=["ES256"],
            audience="authenticated",
            issuer=f"{settings.supabase_url.rstrip('/')}/auth/v1",
            options={
                "require": ["exp", "sub", "iss", "aud"],
            },
        )

    # Legacy shared-secret tokens
    if algorithm == "HS256":
        try:
            response = httpx.get(
                f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
                headers={
                    "apikey": settings.supabase_publishable_key,
                    "Authorization": f"Bearer {token}",
                },
                timeout=10.0,
            )

            response.raise_for_status()
            user = response.json()

            user_id = user.get("id")

            if not user_id:
                raise jwt.InvalidTokenError(
                    "Supabase response has no user ID"
                )

            # Return only identity data confirmed by Supabase.
            return {
                "sub": user_id,
                "email": user.get("email"),
                "user_metadata": user.get("user_metadata") or {},
                "auth_method": "supabase_auth",
            }

        except httpx.HTTPError as exc:
            raise jwt.InvalidTokenError(
                "Supabase rejected or could not verify the token"
            ) from exc

    raise jwt.InvalidTokenError("Unsupported signing algorithm")

