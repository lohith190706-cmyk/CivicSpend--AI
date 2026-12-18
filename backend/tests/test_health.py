"""Tests for root and API v1 health endpoints and application startup."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import DatabaseConnectionError
from app.main import create_app


def test_root_health_returns_ok(client_db_connected: TestClient) -> None:
    response = client_db_connected.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["application"] == "CivicSpend AI"
    assert payload["version"] == "1.0.0"


def test_api_v1_health_when_db_connected(client_db_connected: TestClient) -> None:
    response = client_db_connected.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["version"] == "1.0.0"
    assert payload["database"]["connected"] is True
    assert payload["database"]["status"] == "connected"


def test_api_v1_health_when_db_disconnected_reports_degraded(
    client_db_disconnected: TestClient,
) -> None:
    response = client_db_disconnected.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["database"]["connected"] is False
    assert payload["database"]["status"] == "disconnected"


def test_startup_fails_when_db_unreachable_and_disallowed() -> None:
    strict_settings = Settings(ALLOW_START_WITHOUT_DB=False)
    mock_status = {
        "connected": False,
        "status": "disconnected",
        "detail": "PostgreSQL database is unreachable.",
    }
    with (
        patch("app.main.get_settings", return_value=strict_settings),
        patch("app.main.check_database_health", return_value=mock_status),
    ):
        app = create_app()
        with pytest.raises(DatabaseConnectionError):
            with TestClient(app):
                pass
