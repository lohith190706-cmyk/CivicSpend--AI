"""Tests for Pydantic configuration validation."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_default_settings_values() -> None:
    settings = Settings(_env_file=None)
    assert settings.APP_NAME == "CivicSpend AI"
    assert settings.APP_VERSION == "1.0.0"
    assert settings.API_V1_PREFIX == "/api/v1"
    assert settings.DB_POOL_SIZE == 5


def test_api_prefix_normalization() -> None:
    settings = Settings(_env_file=None, API_V1_PREFIX="api/v1/")
    assert settings.API_V1_PREFIX == "/api/v1"


def test_invalid_port_raises_validation_error() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, BACKEND_PORT=70000)


def test_database_url_escapes_special_characters() -> None:
    settings = Settings(
        _env_file=None,
        DATABASE_URL=None,
        POSTGRES_USER="civic_user",
        POSTGRES_PASSWORD="p@ss:word/123",
        POSTGRES_HOST="db.internal",
        POSTGRES_PORT=5432,
        POSTGRES_DB="civicspend",
    )
    assert (
        settings.sqlalchemy_database_url
        == "postgresql+psycopg://civic_user:p%40ss%3Aword%2F123@db.internal:5432/civicspend"
    )
