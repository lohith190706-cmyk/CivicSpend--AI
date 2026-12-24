"""Live PostgreSQL integration tests for V2.0/V3.0 tables and analytics."""

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import func, select

from app.database.session import SessionLocal, check_database_health
from app.main import create_app
from app.models.procurement import DatasetMetadata, IngestionRun, ProcurementStaging


def _pg_is_reachable() -> bool:
    return bool(check_database_health().get("connected"))


@pytest.mark.skipif(not _pg_is_reachable(), reason="Local PostgreSQL is not reachable")
def test_postgresql_tables_populated() -> None:
    session = SessionLocal()
    try:
        meta_count = session.scalar(select(func.count(DatasetMetadata.id)))
        runs_count = session.scalar(select(func.count(IngestionRun.id)))
        staging_count = session.scalar(select(func.count(ProcurementStaging.id)))
        assert meta_count >= 1
        assert runs_count >= 1
        assert staging_count >= 2000
    finally:
        session.close()


@pytest.mark.skipif(not _pg_is_reachable(), reason="Local PostgreSQL is not reachable")
def test_analytics_overview_uses_live_postgresql() -> None:
    app = create_app()
    with TestClient(app) as client:
        res = client.get("/api/v1/analytics/overview")
        assert res.status_code == 200
        data = res.json()
        assert data["data_source"] == "postgresql"
        assert data["database_connected"] is True
        assert data["total_notices"] >= 2000

        dl_res = client.get("/api/v1/analytics/deadlines")
        assert dl_res.status_code == 200
        assert dl_res.json()["data_source"] == "postgresql"

        status_res = client.get("/api/v1/datasets/status")
        assert status_res.status_code == 200
        assert status_res.json()["database_connected"] is True
        assert status_res.json()["total_imported_records"] >= 2000
