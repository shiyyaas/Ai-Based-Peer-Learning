"""Application configuration, loaded from the environment once per process."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    env: Literal["development", "test", "production"] = "development"
    app_name: str = "CampusBridge API"
    api_prefix: str = "/api/v1"

    database_url: str = "postgresql://postgres@127.0.0.1:5433/campusbridge"
    database_pool_size: int = 10

    # Authentication. `local` issues and verifies tokens itself; `supabase`
    # delegates registration and password flows to Supabase Auth and verifies
    # the JWTs it issues.
    auth_provider: Literal["local", "supabase"] = "local"
    jwt_secret: str = "dev-only-change-me"
    jwt_algorithm: Literal["HS256"] = "HS256"
    jwt_issuer: str = "campusbridge"
    access_token_minutes: int = 60
    refresh_token_days: int = 30
    require_email_verification: bool = False

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_key: str = ""
    supabase_jwks_url: str = ""
    supabase_jwt_secret: str = ""

    # Browser origin allowed to call the API. Comma separated list.
    cors_origins: list[str] = Field(default_factory=lambda: ["http://127.0.0.1:5173", "http://localhost:5173"])

    frontend_url: str = "http://127.0.0.1:5173"
    dev_mode: bool | None = None

    rate_limit_window_seconds: int = 60
    login_rate_limit: int = 10
    register_rate_limit: int = 5
    message_rate_limit: int = 30

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [v.strip() for v in value.split(",") if v.strip()]
        return value

    @property
    def is_dev(self) -> bool:
        if self.dev_mode is not None:
            return self.dev_mode
        return self.env != "production"

    def validate_runtime(self) -> None:
        """Fail fast on unsafe production configuration."""
        if self.env == "production":
            if self.jwt_secret.startswith("dev-only") or len(self.jwt_secret) < 32:
                raise RuntimeError("JWT_SECRET must be a random string of at least 32 characters")
            if self.auth_provider == "supabase" and not (self.supabase_url and self.supabase_service_key):
                raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_KEY are required with AUTH_PROVIDER=supabase")
            if "*" in self.cors_origins:
                raise RuntimeError("Wildcard CORS is not allowed in production")


@lru_cache
def get_settings() -> Settings:
    return Settings()
