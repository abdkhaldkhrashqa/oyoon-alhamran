from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "OYOON ALHAMRAN"
    app_env: str = "development"
    debug: bool = False
    points_answer_accepted: int = Field(default=0, ge=0)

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