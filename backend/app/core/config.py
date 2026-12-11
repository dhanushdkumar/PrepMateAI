"""Core configuration and security settings for PrepMate AI."""

from functools import lru_cache
import secrets
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PLACEHOLDER_API_KEYS = {
    "",
    "your_api_key_here",
    "your_groq_api_key_here",
    "replace_me",
    "changeme",
}
_DEVELOPMENT_JWT_SECRET = secrets.token_urlsafe(48)


class Settings(BaseSettings):
    """Validated application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = Field(default="PrepMate AI Backend")
    APP_ENV: Literal["development", "testing", "staging", "production"] = Field(
        default="development"
    )
    DEBUG: bool = Field(default=True)
    API_PREFIX: str = Field(default="/api")

    CORS_ORIGINS: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173"
    )

    DATABASE_URL: str = Field(default="sqlite:///./prepmate.db")
    JWT_SECRET_KEY: str = Field(default="")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=5, le=1440)
    JWT_REMEMBER_ME_EXPIRE_DAYS: int = Field(default=14, ge=1, le=90)
    AUTH_COOKIE_NAME: str = Field(default="prepmate_access")
    CSRF_COOKIE_NAME: str = Field(default="prepmate_csrf")
    AUTH_COOKIE_SECURE: bool | None = Field(default=None)
    AUTH_COOKIE_SAMESITE: Literal["lax", "strict", "none"] = Field(default="lax")

    AI_PROVIDER: Literal["groq"] = Field(default="groq")
    GROQ_API_KEY: str = Field(default="")
    GROQ_MODEL: str = Field(default="openai/gpt-oss-20b")
    AI_TEMPERATURE: float = Field(default=0.3, ge=0.0, le=2.0)
    AI_MAX_OUTPUT_TOKENS: int = Field(default=4096, ge=256, le=32768)
    AI_TIMEOUT_MS: int = Field(default=30000, ge=1000, le=120000)

    # Configurable Adaptive Learning Thresholds
    ADAPTIVE_WEAK_THRESHOLD: float = Field(default=40.0, ge=0.0, le=100.0)
    ADAPTIVE_GUIDED_MAX: float = Field(default=69.0, ge=0.0, le=100.0)
    ADAPTIVE_INTERMEDIATE_MAX: float = Field(default=84.0, ge=0.0, le=100.0)
    ADAPTIVE_STRONG_THRESHOLD: float = Field(default=85.0, ge=0.0, le=100.0)
    ADAPTIVE_MIN_EVIDENCE_QUESTIONS: int = Field(default=3, ge=1, le=50)
    ADAPTIVE_FEEDBACK_THRESHOLD: int = Field(default=2, ge=1, le=20)

    @field_validator("API_PREFIX")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        """Ensure API prefix starts with a forward slash and has no trailing slash."""
        cleaned = value.strip()
        if not cleaned.startswith("/"):
            raise ValueError("API_PREFIX must start with '/'")
        return cleaned.rstrip("/") or "/api"

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        """Ensure a non-empty database URL is provided."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("DATABASE_URL must not be empty")
        return cleaned

    @field_validator("GROQ_MODEL")
    @classmethod
    def validate_groq_model(cls, value: str) -> str:
        """Ensure a non-empty Groq model identifier is configured."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("GROQ_MODEL must not be empty")
        return cleaned

    @model_validator(mode="after")
    def enforce_production_safety(self) -> "Settings":
        """Ensure debug mode is disabled in production environments."""
        if self.APP_ENV == "production" and self.DEBUG:
            self.DEBUG = False
        if self.AUTH_COOKIE_SAMESITE == "none" and not self.cookie_secure:
            raise ValueError("AUTH_COOKIE_SECURE must be true when SameSite=None is used")
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        """Return parsed, non-empty CORS origins."""
        origins = [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        if not origins:
            raise ValueError("At least one valid origin must be configured in CORS_ORIGINS")
        return origins

    @property
    def is_ai_configured(self) -> bool:
        """Return True when a non-placeholder provider API key is configured."""
        return self.GROQ_API_KEY.strip() not in PLACEHOLDER_API_KEYS

    @property
    def cookie_secure(self) -> bool:
        """Use secure cookies by default in production."""
        if self.AUTH_COOKIE_SECURE is not None:
            return self.AUTH_COOKIE_SECURE
        return self.APP_ENV == "production"

    @property
    def jwt_signing_secret(self) -> str:
        """Return a configured signing secret, or an ephemeral non-production secret."""
        if len(self.JWT_SECRET_KEY) >= 32:
            return self.JWT_SECRET_KEY
        if self.APP_ENV == "production":
            raise ValueError("JWT_SECRET_KEY must contain at least 32 characters in production")
        return _DEVELOPMENT_JWT_SECRET


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
