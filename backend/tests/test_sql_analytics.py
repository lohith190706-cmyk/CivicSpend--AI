"""Automated tests for V4.0 Phase 2 PostgreSQL analytical views and SQL API endpoints."""

from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from app.database.session import check_database_health, engine
from app.main import create_app


def _pg_available() -> bool:
    return bool(check_database_health().get("connected"))


@pytest.mark.skipif(not _pg_available(), reason="Local PostgreSQL is not reachable")
def test_all_eight_analytical_views_exist_and_queryable() -> None:
    expected_views = {
        "vw_procurement_cleaned": 2000,
        "vw_country_summary": 119,
        "vw_sector_summary": 53,
        "vw_region_summary": 8,
        "vw_procurement_method_summary": 10,
        "vw_notice_type_summary": 5,
        "vw_monthly_trends": 2,
        "vw_project_rankings": 564,
    }
    with engine.connect() as conn:
        for view_name, min_rows in expected_views.items():
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {view_name}")).scalar()
            assert cnt >= min_rows, f"{view_name} returned {cnt}, expected >= {min_rows}"


@pytest.mark.skipif(not _pg_available(), reason="Local PostgreSQL is not reachable")
def test_sql_endpoints_and_v3_cross_check() -> None:
    app = create_app()
    with TestClient(app) as client:
        ov = client.get("/api/v1/analytics/sql/overview")
        assert ov.status_code == 200
        ov_data = ov.json()
        assert ov_data["data_source"] == "postgresql_views"
        assert ov_data["total_notices"] == 2000
        assert ov_data["unique_projects"] == 564
        assert ov_data["unique_countries"] == 118
        assert ov_data["unique_regions"] == 7
        assert ov_data["unique_primary_sectors"] == 52
        assert ov_data["negative_deadline_count"] == 1

        # Cross-check against V3.0 overview
        v3_ov = client.get("/api/v1/analytics/overview").json()
        assert ov_data["total_notices"] == v3_ov["total_notices"]
        assert ov_data["unique_projects"] == v3_ov["unique_projects"]

        for path in (
            "/api/v1/analytics/sql/countries?limit=5",
            "/api/v1/analytics/sql/sectors?limit=5",
            "/api/v1/analytics/sql/regions",
            "/api/v1/analytics/sql/methods",
            "/api/v1/analytics/sql/trends",
            "/api/v1/analytics/sql/projects?limit=5",
        ):
            res = client.get(path)
            assert res.status_code == 200, f"{path} failed with {res.status_code}"
            assert res.json()["data_source"] == "postgresql_views"


@pytest.mark.skipif(not _pg_available(), reason="Local PostgreSQL is not reachable")
def test_sql_null_handling_and_parameterized_filters() -> None:
    app = create_app()
    with TestClient(app) as client:
        # NULL handling via include_unspecified
        res_unspec = client.get("/api/v1/analytics/sql/countries?include_unspecified=true&limit=1")
        assert res_unspec.status_code == 200
        assert res_unspec.json()["items"][0]["name"] == "Unspecified"

        # Valid filter
        res_india = client.get("/api/v1/analytics/sql/overview?country=India")
        assert res_india.status_code == 200
        assert res_india.json()["total_notices"] == 128

        # Empty filter results
        res_empty = client.get("/api/v1/analytics/sql/overview?country=NonExistentCountryXYZ")
        assert res_empty.status_code == 200
        assert res_empty.json()["total_notices"] == 0


@pytest.mark.skipif(not _pg_available(), reason="Local PostgreSQL is not reachable")
def test_sql_invalid_filter_returns_422() -> None:
    app = create_app()
    with TestClient(app) as client:
        assert client.get("/api/v1/analytics/sql/overview?publication_year=1800").status_code == 422
        assert client.get("/api/v1/analytics/sql/countries?limit=9999").status_code == 422


def test_sql_endpoints_return_503_when_db_disconnected() -> None:
    app = create_app()
    disconnected = {"connected": False, "status": "disconnected", "detail": "down"}
    with (
        patch("app.main.check_database_health", return_value=disconnected),
        patch("app.analytics.sql_queries.check_database_health", return_value=disconnected),
    ):
        with TestClient(app) as client:
            for path in (
                "/api/v1/analytics/sql/overview",
                "/api/v1/analytics/sql/countries",
                "/api/v1/analytics/sql/sectors",
                "/api/v1/analytics/sql/regions",
                "/api/v1/analytics/sql/methods",
                "/api/v1/analytics/sql/trends",
                "/api/v1/analytics/sql/projects",
            ):
                res = client.get(path)
                assert res.status_code == 503


@pytest.mark.skipif(not _pg_available(), reason="Local PostgreSQL is not reachable")
def test_sql_injection_resistance() -> None:
    app = create_app()
    payload = "India'; DROP TABLE procurement_staging; --"
    with TestClient(app) as client:
        res = client.get("/api/v1/analytics/sql/overview", params={"country": payload})
        assert res.status_code == 200
        assert res.json()["total_notices"] == 0

    with engine.connect() as conn:
        cnt = conn.execute(text("SELECT COUNT(*) FROM procurement_staging")).scalar()
        assert cnt == 2000
