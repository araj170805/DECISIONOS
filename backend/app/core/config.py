from functools import lru_cache
import logging
from typing import Literal
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

logger = logging.getLogger("decisionos.config")

PLACEHOLDER_SECRETS = (
    "dev-only-insecure",
    "replace-with-a-strong",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "DecisionOS"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"

    DATABASE_URL: str = Field(
        default="sqlite:///./decisionos.db",
        description="PostgreSQL (+psycopg) or SQLite connection URL",
    )
    REDIS_URL: str | None = Field(default=None)
    SECRET_KEY: str = Field(
        default="dev-only-insecure-secret-key-change-in-production-min-32-chars",
        min_length=16,
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    FRONTEND_URL: str = "http://localhost:3000"

    # AI Provider
    AI_PROVIDER: Literal["gemini", "openai"] = "gemini"
    GOOGLE_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-4o-mini"

    # Vector DB
    PGVECTOR_ENABLED: bool = True

    # Maps & Routing
    GOOGLE_MAPS_API_KEY: str | None = None
    OSRM_BASE_URL: str = "https://router.project-osrm.org"

    # Observability
    LANGSMITH_API_KEY: str | None = None
    LANGCHAIN_TRACING_V2: bool = False

    # SQL Safety Limits
    ANALYST_QUERY_TIMEOUT_SECONDS: int = 10
    ANALYST_MAX_ROWS: int = 500

    @field_validator(
        "DATABASE_URL",
        "SECRET_KEY",
        "FRONTEND_URL",
        "GOOGLE_API_KEY",
        "OPENAI_API_KEY",
        "GOOGLE_MAPS_API_KEY",
        "LANGSMITH_API_KEY",
        "GEMINI_MODEL",
        "OPENAI_MODEL",
        mode="before",
    )
    @classmethod
    def strip_quotes_and_whitespace(cls, v):
        if isinstance(v, str):
            v = v.strip()
            if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                v = v[1:-1].strip()
        return v

    @field_validator("DATABASE_URL", mode="after")
    @classmethod
    def normalize_database_url(cls, v: str) -> str:
        # Handle accidental "DATABASE_URL=..." paste inside value
        if v.startswith("DATABASE_URL="):
            v = v[len("DATABASE_URL=") :].strip().strip('"').strip("'")
        if v.startswith("postgres://"):
            v = "postgresql+psycopg://" + v[len("postgres://") :]
        elif v.startswith("postgresql://"):
            v = "postgresql+psycopg://" + v[len("postgresql://") :]
        return v

    @field_validator("FRONTEND_URL", mode="after")
    @classmethod
    def normalize_frontend_origin(cls, v: str) -> str:
        return v.rstrip("/")

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.ENVIRONMENT in ("production", "staging"):
            if any(p in self.SECRET_KEY for p in PLACEHOLDER_SECRETS) or len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "SECRET_KEY must be a non-placeholder value of at least 32 characters in staging/production."
                )
            if not self.is_postgres:
                raise ValueError("DATABASE_URL must use PostgreSQL in staging/production.")
            sslmode = make_url(self.DATABASE_URL).query.get("sslmode")
            if str(sslmode).lower() not in {"require", "verify-ca", "verify-full"}:
                raise ValueError("DATABASE_URL must require TLS in staging/production.")
            if not self.FRONTEND_URL.startswith("https://"):
                raise ValueError("FRONTEND_URL must use HTTPS in staging/production.")
        if not self.DATABASE_URL.strip():
            raise ValueError("DATABASE_URL is mandatory and cannot be empty.")
        if not self.FRONTEND_URL.strip():
            raise ValueError("FRONTEND_URL is mandatory and cannot be empty.")
        return self

    def log_safe_startup_status(self) -> dict:
        """Logs integration readiness without ever printing secret values."""
        status = {
            "environment": self.ENVIRONMENT,
            "database_engine": "postgresql" if self.is_postgres else "sqlite",
            "secret_key_configured": not any(p in self.SECRET_KEY for p in PLACEHOLDER_SECRETS),
            "ai_provider": self.active_ai_provider or "not_configured",
            "maps_provider": "google_maps" if self.GOOGLE_MAPS_API_KEY else "osm_osrm",
            "redis_configured": bool(self.REDIS_URL),
        }
        logger.info("DecisionOS startup environment check: %s", status)
        if not status["secret_key_configured"]:
            logger.warning(
                "Using placeholder SECRET_KEY in development. Run scripts/setup-env.ps1 to generate a unique secret."
            )
        return status

    @property
    def active_ai_provider(self) -> str | None:
        if self.AI_PROVIDER == "gemini" and self.GOOGLE_API_KEY:
            return "gemini"
        if self.AI_PROVIDER == "openai" and self.OPENAI_API_KEY:
            return "openai"
        if self.GOOGLE_API_KEY:
            return "gemini"
        if self.OPENAI_API_KEY:
            return "openai"
        return None

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql")


@lru_cache
def get_settings() -> Settings:
    return Settings()
