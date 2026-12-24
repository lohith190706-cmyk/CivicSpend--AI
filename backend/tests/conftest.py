"""Shared Pytest fixtures for CivicSpend AI backend tests."""

from collections.abc import Generator
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client_db_connected() -> Generator[TestClient, None, None]:
    """TestClient with mocked healthy PostgreSQL connection."""
    mock_status = {
        "connected": True,
        "status": "connected",
        "detail": "PostgreSQL connection verified.",
    }
    with (
        patch("app.main.check_database_health", return_value=mock_status),
        patch("app.services.system_service.check_database_health", return_value=mock_status),
        patch("app.analytics.service.check_database_health", return_value=mock_status),
    ):
        app = create_app()
        with TestClient(app) as client:
            yield client


@pytest.fixture
def client_db_disconnected() -> Generator[TestClient, None, None]:
    """TestClient with mocked unreachable PostgreSQL connection."""
    mock_status = {
        "connected": False,
        "status": "disconnected",
        "detail": "PostgreSQL database is unreachable.",
    }
    with (
        patch("app.main.check_database_health", return_value=mock_status),
        patch("app.services.system_service.check_database_health", return_value=mock_status),
        patch("app.analytics.service.check_database_health", return_value=mock_status),
    ):
        app = create_app()
        with TestClient(app) as client:
            yield client
