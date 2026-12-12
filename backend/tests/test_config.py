import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.mark.parametrize(
    "overrides",
    [
        {"DATABASE_URL": "sqlite:///./decisionos.db"},
        {"DATABASE_URL": "postgresql+psycopg://user:pass@db.example/neondb"},
        {"SECRET_KEY": "too-short"},
        {"FRONTEND_URL": "http://app.example"},
    ],
)
def test_production_settings_reject_unsafe_configuration(overrides: dict[str, str]) -> None:
    config = {
        "DATABASE_URL": "postgresql+psycopg://user:pass@db.example/neondb?sslmode=require",
        "SECRET_KEY": "a" * 40,
        "FRONTEND_URL": "https://app.example",
        "ENVIRONMENT": "production",
        **overrides,
    }

    with pytest.raises(ValidationError):
        Settings(_env_file=None, **config)


def test_production_settings_accept_secure_postgres_configuration() -> None:
    settings = Settings(
        _env_file=None,
        DATABASE_URL="postgresql+psycopg://user:pass@db.example/neondb?sslmode=require",
        SECRET_KEY="a" * 40,
        FRONTEND_URL="https://app.example/",
        ENVIRONMENT="production",
    )

    assert settings.is_postgres
    assert settings.FRONTEND_URL == "https://app.example"
