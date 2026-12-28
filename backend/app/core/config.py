from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "OYOON ALHAMRAN"
    app_env: str = "development"
    debug: bool = False
    points_answer_accepted: int = Field(default=0, ge=0)

    # AI provider. Disabled until a provider, key and model are all set.
    ai_provider: str = "disabled"
    ai_api_key: SecretStr | None = None
    ai_model: str = ""
    ai_max_output_tokens: int = Field(default=1500, ge=100, le=8000)
    ai_timeout_seconds: float = Field(default=60, gt=0, le=240)

    # Private files. Relative paths are resolved from backend/.
    file_storage_dir: str = "var/private_files"
    file_max_upload_bytes: int = Field(default=104_857_600, gt=0)

    # Local PostgreSQL
    database_url: str

    # Supabase
    supabase_url: str
    supabase_publishable_key: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()