from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Kforce Tech API"
    app_version: str = "1.0.0"
    environment: str = "development"
    host: str = "127.0.0.1"
    port: int = 8081
    reload: bool = False

    database_url: str | None = None
    supabase_url: str | None = None
    supabase_publishable_key: SecretStr | None = None
    supabase_db_host: str | None = None
    supabase_db_port: int | None = Field(default=None, gt=0, le=65535)
    supabase_db_name: str | None = None
    supabase_db_user: str | None = None
    supabase_db_password: SecretStr | None = None
    supabase_db_ssl_ca_path: str | None = None
    jwt_secret_key: str | None = None
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    cors_allowed_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
