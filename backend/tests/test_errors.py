"""Tests for centralized FastAPI exception handling."""

from fastapi.testclient import TestClient

from app.core.exceptions import DatabaseConnectionError
from app.main import create_app


def test_not_found_returns_standard_error_envelope(
    client_db_connected: TestClient,
) -> None:
    response = client_db_connected.get("/api/v1/nonexistent")
    assert response.status_code == 404
    payload = response.json()
    assert "error" in payload
    assert payload["error"]["code"] == "HTTP_404"


def test_custom_civicspend_error_handler() -> None:
    app = create_app()

    @app.get("/_test/db-error")
    def raise_db_error() -> None:
        raise DatabaseConnectionError("Simulated DB outage")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/_test/db-error")
    assert response.status_code == 503
    payload = response.json()
    assert payload["error"]["code"] == "DATABASE_UNAVAILABLE"
    assert payload["error"]["message"] == "Simulated DB outage"


def test_unhandled_exception_returns_safe_500() -> None:
    app = create_app()

    @app.get("/_test/crash")
    def crash() -> None:
        raise RuntimeError("sensitive internal trace")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/_test/crash")
    assert response.status_code == 500
    payload = response.json()
    assert payload["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "sensitive internal trace" not in response.text
