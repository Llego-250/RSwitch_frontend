from typing import Literal
from urllib.parse import urlparse

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings

MIN_SECRET_LENGTH = 32
DEMO_PASSWORD = "Rdip-Demo-2026!"
SAMPLE_MINIO_SECRET = "rdip-secret"
PLACEHOLDER_MARKERS = ("change-me", "changeme", "replace-with")


class Settings(BaseSettings):
    # Production unless development is chosen: refuses sample credentials and demo data.
    app_env: Literal["development", "production"] = "production"
    # Creates the first administrator when the database has no user.
    bootstrap_admin_email: str = "admin@rswitch.rw"
    bootstrap_admin_password: str = ""

    database_url: str = "postgresql://rdip:rdip@postgres:5432/rdip"
    jwt_secret: str = ""  # required, see _require_strong_secret
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 60 * 12

    minio_endpoint: str = "minio:9000"
    minio_access_key: str = "rdip"
    minio_secret_key: str = SAMPLE_MINIO_SECRET
    minio_secure: bool = False
    minio_bucket: str = "rdip"

    # "minio" or "local" (filesystem under local_storage_dir, for dev without MinIO).
    storage_backend: str = "minio"
    local_storage_dir: str = "./storage"

    # Comma-separated list of origins allowed to call the API.
    cors_origins: str = "http://localhost:5173,http://localhost:5183"

    # Outbound email only (SRS §16). With no smtp_host every message is still
    # recorded in the EmailOutbox table (status "Logged") so it can be audited
    # and demoed without a mail server.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = True
    email_from: str = "RDIP <no-reply@rswitch.rw>"
    # Frontend base URL used to build links in emails (reset, invitation).
    app_base_url: str = "http://localhost:5173"

    # Secret for encrypting integration credentials at rest (SRS §10.2, §17.2).
    # Falls back to a key derived from jwt_secret when empty.
    encryption_key: str = ""

    # API rate limiting (SRS §17.2): per authenticated user and per client IP.
    rate_limit_enabled: bool = True
    rate_limit_per_user: int = 100
    rate_limit_per_ip: int = 1000

    # Requests handled at once; the others wait their turn.
    max_active_requests: int = 20

    # Governance, AI alerts, inclusion and pipeline monitor (after Option 1).
    rdip_enable_extended_modules: bool = False

    # Signed events for n8n; an empty URL disables them.
    webhook_url: str = ""
    webhook_secret: str = ""

    # Demo seed only: fictional institution names instead of real ones.
    demo_anonymize: bool = True

    @field_validator("app_env", mode="before")
    @classmethod
    def _normalise_environment(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("jwt_secret", "encryption_key")
    @classmethod
    def _require_strong_secret(cls, value: str, info) -> str:
        if info.field_name == "encryption_key" and not value:
            return value
        return cls._require_strong_secret_value(info.field_name.upper(), value)

    @staticmethod
    def _require_strong_secret_value(name: str, value: str) -> str:
        if len(value) < MIN_SECRET_LENGTH or any(marker in value.lower() for marker in PLACEHOLDER_MARKERS):
            raise ValueError(
                f"{name} must be a random value of at least {MIN_SECRET_LENGTH} characters. "
                'Generate one with: python -c "import secrets; print(secrets.token_urlsafe(48))"'
            )
        return value

    @model_validator(mode="after")
    def _require_signed_webhooks(self):
        if not self.webhook_url:
            return self
        parts = urlparse(self.webhook_url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError("WEBHOOK_URL must be an http(s) address")
        self._require_strong_secret_value("WEBHOOK_SECRET", self.webhook_secret)
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @model_validator(mode="after")
    def _require_production_secrets(self):
        if not self.is_production:
            return self
        if not self.encryption_key or self.encryption_key == self.jwt_secret:
            raise ValueError("ENCRYPTION_KEY must be set in production and differ from JWT_SECRET")
        if self.storage_backend == "minio" and self.minio_secret_key == SAMPLE_MINIO_SECRET:
            raise ValueError("MINIO_SECRET_KEY still has its sample value")
        return self

    class Config:
        env_file = ".env"


settings = Settings()
