"""Tests for system information endpoint and secret redaction."""

from fastapi.testclient import TestClient


def test_system_info_returns_non_sensitive_metadata(
    client_db_connected: TestClient,
) -> None:
    response = client_db_connected.get("/api/v1/system/info")
    assert response.status_code == 200
    payload = response.json()

    assert payload["application"] == "CivicSpend AI"
    assert payload["version"] == "1.0.0"
    assert payload["api_prefix"] == "/api/v1"
    assert "python_version" in payload
    assert payload["database"]["connected"] is True
    assert payload["capabilities"]["analytics"] == "planned_v2"


def test_system_info_does_not_expose_secrets(
    client_db_connected: TestClient,
) -> None:
    response = client_db_connected.get("/api/v1/system/info")
    raw_text = response.text.lower()
    for sensitive_key in ("password", "postgres_password", "database_url", "secret"):
        assert sensitive_key not in raw_text
