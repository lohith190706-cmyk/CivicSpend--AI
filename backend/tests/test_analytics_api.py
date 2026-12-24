"""Tests for V3.0 FastAPI analytics endpoints."""

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient


def test_analytics_overview_endpoint(client_db_disconnected: TestClient) -> None:
    res = client_db_disconnected.get("/api/v1/analytics/overview")
    assert res.status_code == 200
    data = res.json()
    assert data["data_source"] == "processed_csv"
    assert data["database_connected"] is False
    assert data["total_notices"] == 2000
    assert data["unique_projects"] == 564


def test_analytics_countries_endpoint(client_db_disconnected: TestClient) -> None:
    res = client_db_disconnected.get("/api/v1/analytics/countries?limit=5")
    assert res.status_code == 200
    data = res.json()
    assert len(data["top_countries"]) == 5
    assert data["top_countries"][0]["label"] == "India"


def test_analytics_countries_rejects_invalid_limit(client_db_disconnected: TestClient) -> None:
    res = client_db_disconnected.get("/api/v1/analytics/countries?limit=9999")
    assert res.status_code == 422


def test_analytics_regions_endpoint(client_db_disconnected: TestClient) -> None:
    res = client_db_disconnected.get("/api/v1/analytics/regions")
    assert res.status_code == 200
    data = res.json()
    assert len(data["regions"]) > 0
    assert "Western and Central Africa" in data["region_by_notice_type"]


def test_analytics_sectors_endpoint(client_db_disconnected: TestClient) -> None:
    res = client_db_disconnected.get("/api/v1/analytics/sectors?limit=5")
    assert res.status_code == 200
    data = res.json()
    assert len(data["top_sectors"]) == 5


def test_analytics_procurement_methods_endpoint(client_db_disconnected: TestClient) -> None:
    res = client_db_disconnected.get("/api/v1/analytics/procurement-methods")
    assert res.status_code == 200
    data = res.json()
    assert len(data["methods"]) > 0
    assert len(data["notice_types"]) == 5


def test_analytics_trends_endpoint(client_db_disconnected: TestClient) -> None:
    res = client_db_disconnected.get("/api/v1/analytics/trends")
    assert res.status_code == 200
    data = res.json()
    assert data["min_publication_date"] == "2026-11-30"
    assert data["max_publication_date"] == "2026-12-16"
    assert len(data["monthly_counts"]) >= 2


def test_analytics_deadlines_endpoint(client_db_disconnected: TestClient) -> None:
    res = client_db_disconnected.get("/api/v1/analytics/deadlines")
    assert res.status_code == 200
    data = res.json()
    assert data["valid_count"] == 1999
    assert data["invalid_negative_count"] == 1
    assert data["max_days"] == 83


def test_analytics_returns_404_when_cleaned_csv_missing(client_db_disconnected: TestClient) -> None:
    with patch("app.analytics.service.CLEANED_CSV_PATH", Path("nonexistent_cleaned.csv")):
        res = client_db_disconnected.get("/api/v1/analytics/overview")
    assert res.status_code == 404
