"""Typed application settings loaded from environment variables / .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Central, validated configuration for the EverPages API.

    Values are read from process environment first, then from
    ``backend/.env`` and finally from the project root ``.env``.
    """

    model_config = SettingsConfigDict(
        env_file=(BACKEND_DIR / ".env", PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # -- Application ------------------------------------------------------
    app_name: str = "EverPages API"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_version: str = "0.1.0"
    debug: bool = False
    log_level: str = "INFO"

    # -- API --------------------------------------------------------------
    api_v1_prefix: str = "/api/v1"
    api_title: str = "EverPages API"
    api_description: str = (
        "EverPages is a digital slam book and emotional memory preservation "
        "platform. This API serves the EverPages web client."
    )
    # Comma-separated string; decoded by `cors_origins_list`.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # -- Security ---------------------------------------------------------
    secret_key: str = Field(
        default="dev-only-insecure-secret-change-me",
        description="Signing secret. MUST be overridden in production.",
    )
    session_cookie_name: str = "everpages_session"
    session_ttl_hours: int = 168
    session_cookie_secure: bool = False
    # "none" is required when the frontend and API are on different sites
    # (for example Vercel + Render). Browsers only accept it with Secure.
    session_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    session_cookie_domain: str | None = None

    argon2_time_cost: int = 3
    argon2_memory_cost: int = 65536
    argon2_parallelism: int = 4

    # -- Public guest flow ------------------------------------------------
    public_access_token_ttl_hours: int = 2
    trusted_proxy_hops: int = 0
    rate_limit_contribution_ip_10m: int = 5
    rate_limit_contribution_ip_day: int = 20
    rate_limit_contribution_diary_day: int = 200
    rate_limit_unlock_failures: int = 5
    rate_limit_login_failures: int = 5
    rate_limit_register_per_hour: int = 10
    rate_limit_password_reset_per_hour: int = 5
    contribution_meta_retention_days: int = 90
    max_public_body_bytes: int = 64 * 1024
    turnstile_secret_key: str | None = None

    # -- Operations -------------------------------------------------------
    # Shared secret for POST /api/v1/internal/run-scheduler.
    scheduler_token: str | None = None
    # AES-256-GCM key for capsule and letter text at rest. 32 bytes as hex or
    # base64. Required in production and staging; see docs/SECURITY.md.
    content_encryption_key: str | None = None
    content_encryption_key_id: str = "v1"
    # JSON object of old key id to key. Reads still work after a rotation,
    # while new writes use the active key. Remove these after re-encryption.
    content_encryption_old_keys: str | None = None

    # -- Email (optional; letters stay scheduled without it) --------------
    # Public web address used in verification and reset links.
    frontend_base_url: str = "http://127.0.0.1:5173"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_use_tls: bool = True
    email_from: str = "EverPages <no-reply@everpages.local>"

    # -- Scheduled work ---------------------------------------------------
    scheduler_interval_seconds: int = 300
    scheduler_batch_size: int = 50

    # -- MongoDB ----------------------------------------------------------
    mongodb_uri: str = "mongodb://127.0.0.1:27017"
    mongodb_db_name: str = "everpages"
    mongodb_server_selection_timeout_ms: int = 5000
    mongodb_connect_timeout_ms: int = 10000
    mongodb_max_pool_size: int = 50
    mongodb_create_indexes: bool = True
    # When false a failed startup connection is logged, not raised, so the
    # health endpoints can still report the real state.
    mongodb_required: bool = False

    @field_validator("log_level")
    @classmethod
    def _normalise_log_level(cls, value: str) -> str:
        level = value.upper()
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if level not in allowed:
            raise ValueError(f"LOG_LEVEL must be one of {sorted(allowed)}")
        return level

    @model_validator(mode="after")
    def _check_cookie_policy(self) -> "Settings":
        """A SameSite=None cookie is only accepted by browsers over HTTPS."""
        if self.session_cookie_samesite == "none" and not self.session_cookie_secure:
            raise ValueError(
                "SESSION_COOKIE_SAMESITE=none requires SESSION_COOKIE_SECURE=true."
            )
        if self.is_production and not self.session_cookie_secure:
            raise ValueError("SESSION_COOKIE_SECURE must be true in production.")
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        """Return the configured CORS origins as a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_testing(self) -> bool:
        return self.app_env == "test"

    @property
    def email_configured(self) -> bool:
        return bool(self.smtp_host and self.email_from)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached settings instance (import-safe singleton)."""
    return Settings()


settings = get_settings()
