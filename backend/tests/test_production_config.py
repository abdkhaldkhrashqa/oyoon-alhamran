from pydantic import ValidationError
import pytest

from app.core.config import Settings


@pytest.fixture
def base_settings():
    return {
        "database_url": "postgresql+asyncpg://test:test@localhost/test",
        "supabase_url": "https://example.supabase.co",
        "supabase_publishable_key": "test",
    }


def test_production_rejects_debug_true(base_settings):
    with pytest.raises(ValidationError):
        Settings(
            **base_settings,
            app_env="production",
            debug=True,
        )


def test_production_accepts_debug_false(base_settings):
    settings = Settings(
        **base_settings,
        app_env="production",
        debug=False,
    )

    assert settings.debug is False


def test_cors_origins_are_normalized(base_settings):
    settings = Settings(
        **base_settings,
        cors_origins=[
            "http://localhost:3000/",
            "http://localhost:5173",
        ],
    )

    assert settings.cors_origins == [
        "http://localhost:3000",
        "http://localhost:5173",
    ]


def test_cors_rejects_wildcard(base_settings):
    with pytest.raises(ValidationError):
        Settings(
            **base_settings,
            cors_origins=["*"],
        )


def test_cors_empty_by_default(base_settings):
    settings = Settings(**base_settings)

    assert settings.cors_origins == []
