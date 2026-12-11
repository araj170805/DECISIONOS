from functools import lru_cache
from typing import Literal
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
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
    GEMINI_MODEL: str = "gemini-2.5-flash"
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

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.ENVIRONMENT == "production" and "dev-only-insecure" in self.SECRET_KEY:
            raise ValueError("SECRET_KEY must be set to a secure random string in production.")
        return self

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
