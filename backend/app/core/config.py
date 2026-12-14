"""
Core Layer: Application Settings

Pydantic-based configuration from environment variables.

Clean Architecture Layer: Core
Responsibility: Provide application configuration settings
"""
import re
from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings
from typing import Literal, Optional

# NOTE: Sensitive credentials (DATABASE_URL, SECRET_KEY, SMTP_USERNAME, SMTP_PASSWORD, EMAIL_FROM_ADDRESS)
# should be set in the .env file, not hardcoded here.


class Settings(BaseSettings):
    PROJECT_NAME: str = "Backend Platform"
    VERSION: str = "2.0.0"
    API_PREFIX: str = "/api"
    RUN_SEEDS: bool = False

    # Error monitoring is disabled when no DSN is configured.
    SENTRY_DSN: Optional[str] = None
    SENTRY_ENVIRONMENT: str = "local"
    
    # Database (PostgreSQL only)
    # PostgreSQL: postgresql+asyncpg://user:password@localhost:5432/oc_hq
    DATABASE_URL: str = "postgresql+asyncpg://localhost:5432/oc_hq"
    
    # For sync operations (Alembic migrations)
    # PostgreSQL: postgresql://user:password@localhost:5432/oc_hq
    DATABASE_URL_SYNC: Optional[str] = None
    
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    PASSWORD_MIN_LENGTH: int = 12
    PASSWORD_MAX_LENGTH: int = 128
    SETUP_TOKEN: Optional[str] = None
    LOGIN_MAX_FAILED_ATTEMPTS: int = 5
    LOGIN_LOCKOUT_MINUTES: int = 15
    LOGIN_RATE_LIMIT: str = "10/minute"
    REGISTRATION_RATE_LIMIT: str = "5/minute"
    REGISTRATION_INVITE_EXPIRE_DAYS: int = 7
    EMAIL_VERIFICATION_EXPIRE_HOURS: int = 24
    REGISTRATION_RESEND_COOLDOWN_SECONDS: int = 60
    REGISTRATION_MAX_SENDS: int = 5
    REGISTRATION_DATA_RETENTION_DAYS: int = 7
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_STORAGE_URI: str = "memory://"

    # Database pool settings (PostgreSQL only; ignored for SQLite)
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_RECYCLE: int = 1800  # seconds
    DB_ECHO: bool = False

    REFRESH_TOKEN_COOKIE_NAME: str = "refresh_token"
    REFRESH_TOKEN_COOKIE_SECURE: bool = True
    REFRESH_TOKEN_COOKIE_SAMESITE: str = "lax"
    ATTENDANCE_TIMEZONE: str = "Asia/Manila"
    PAYROLL_TIMEZONE: str = "Asia/Manila"
    
    # Feature flags
    PURCHASE_ORDER_ENABLED: bool = False  # When False, PR flows directly to Purchase Receipt (skip PO)

    # GROQ_API_KEY belongs in backend/.env or a secret store, never in source.
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    ASSISTANT_DAILY_MESSAGE_LIMIT: int = 20
    ASSISTANT_CONVERSATION_RETENTION_DAYS: int = 7
    ASSISTANT_USAGE_RETENTION_DAYS: int = 7
    ASSISTANT_MAX_OUTPUT_TOKENS: int = 800
    ASSISTANT_PROVIDER_REQUESTS_PER_MINUTE: int = 20
    ASSISTANT_PROVIDER_TOKENS_PER_MINUTE: int = 6000

    # File uploads
    UPLOAD_DIR: str = str(Path(__file__).resolve().parents[2] / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 10

    # Email / SMTP
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USE_TLS: bool = True
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    EMAIL_FROM_ADDRESS: Optional[str] = None
    EMAIL_FROM_NAME: str = "System Notifications"
    EMAIL_ENABLED: bool = True
    SMTP_TIMEOUT_SECONDS: int = 10
    # "gmail_api" sends over HTTPS (port 443) for hosts that block SMTP ports.
    EMAIL_TRANSPORT: Literal["smtp", "gmail_api"] = "smtp"
    GMAIL_OAUTH_CLIENT_ID: Optional[str] = None
    GMAIL_OAUTH_CLIENT_SECRET: Optional[str] = None
    GMAIL_OAUTH_REFRESH_TOKEN: Optional[str] = None

    BAHANDI_WORKSPACE_ID: str = "workspace-bahandi"
    BAHANDI_PRESS_DRAFT_URL: Optional[str] = None
    BAHANDI_PRESS_DRAFT_TOKEN: Optional[str] = None
    BAHANDI_INTEGRATION_WORKER_TOKEN: Optional[str] = None
    BAHANDI_HTTP_TIMEOUT_SECONDS: int = 10

    # Deep links in notification emails (no trailing slash)
    PUBLIC_APP_URL: str = "http://localhost:3000/"
    # Optional dedicated short-link origin (for example https://go.example.com).
    # The compact /s/<slug> path is appended automatically. When unset, short links use PUBLIC_APP_URL.
    PUBLIC_SHORT_URL: Optional[str] = None

    CORS_ORIGINS: list[str] = [
        "https://eamvue.cubeworksinnovation.com",
        "http://eamvue.cubeworksinnovation.com",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "http://localhost:3002",
        "http://127.0.0.1:3002",
    ]

    # Socket.IO CORS origins. If not set, fall back to CORS_ORIGINS.
    # Provide as JSON array in .env, e.g.
    # SOCKETIO_CORS_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]
    SOCKETIO_CORS_ORIGINS: Optional[list[str]] = None

    @property
    def socketio_cors_origins(self) -> list[str]:
        if self.SOCKETIO_CORS_ORIGINS:
            return self.SOCKETIO_CORS_ORIGINS
        return self.CORS_ORIGINS
    
    CORS_ALLOW_LOCALHOST: bool = False

    @property
    def cors_localhost_regex(self) -> Optional[str]:
        return r"https?://(localhost|127\.0\.0\.1)(:\d+)?" if self.CORS_ALLOW_LOCALHOST else None

    def is_allowed_origin(self, origin: str) -> bool:
        if origin in self.CORS_ORIGINS:
            return True
        regex = self.cors_localhost_regex
        return bool(regex and re.fullmatch(regex, origin))

    @property
    def sync_database_url(self) -> str:
        """Get sync database URL for Alembic migrations."""
        if self.DATABASE_URL_SYNC:
            return self.DATABASE_URL_SYNC
        # Convert async URL to sync URL
        url = self.DATABASE_URL
        return url.replace("postgresql+asyncpg", "postgresql")
    
    @field_validator("SECRET_KEY")
    @classmethod
    def _secret_key_is_strong(cls, value: str) -> str:
        if len(value) < 32 or value.startswith("your-secret-key"):
            raise ValueError("SECRET_KEY must be at least 32 characters and not a placeholder")
        return value

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
