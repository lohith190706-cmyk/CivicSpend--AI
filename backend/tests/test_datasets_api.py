"""Tests for V2.0 dataset registry, status, and ingestion API endpoints."""

from datetime import datetime, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.schemas.datasets import (
    DatasetInfo,
    DatasetListResponse,
    DatasetStatusResponse,
    IngestionHistoryResponse,
    IngestionRunItem,
)


def test_get_datasets_endpoint(client_db_connected: TestClient) -> None:
    mock_resp = DatasetListResponse(
        database_connected=True,
        datasets=[
            DatasetInfo(
                dataset_key="world_bank_procurement_notices_ds00979",
                name="World Bank Procurement Notices (DS00979)",
                source_name="World Bank Finances One",
                source_url="https://financesone.worldbank.org/procurement-notice/DS00979",
                license_name="CC BY 4.0",
                file_format="json",
                remote_record_count=430209,
                available_locally=True,
            )
        ],
    )
    with patch("app.api.routes.datasets.list_datasets", return_value=mock_resp):
        res = client_db_connected.get("/api/v1/datasets")
    assert res.status_code == 200
    data = res.json()
    assert data["database_connected"] is True
    assert len(data["datasets"]) == 1
    assert data["datasets"][0]["dataset_key"] == "world_bank_procurement_notices_ds00979"


def test_get_datasets_status_endpoint(client_db_disconnected: TestClient) -> None:
    mock_status = DatasetStatusResponse(
        database_connected=False,
        raw_file_available=True,
        processed_file_available=True,
        total_imported_records=0,
    )
    with patch("app.api.routes.datasets.get_dataset_status", return_value=mock_status):
        res = client_db_disconnected.get("/api/v1/datasets/status")
    assert res.status_code == 200
    data = res.json()
    assert data["database_connected"] is False
    assert data["raw_file_available"] is True


def test_get_ingestion_history_endpoint(client_db_connected: TestClient) -> None:
    now = datetime.now(timezone.utc)
    mock_hist = IngestionHistoryResponse(
        database_connected=True,
        runs=[
            IngestionRunItem(
                run_uuid="test-run-123",
                status="completed",
                source_file="world_bank_ds00979_valid.csv",
                total_examined=10,
                valid_records=9,
                rejected_records=1,
                inserted_records=9,
                skipped_duplicates=0,
                started_at=now,
                completed_at=now,
            )
        ],
    )
    with patch("app.api.routes.ingestion.get_ingestion_history", return_value=mock_hist):
        res = client_db_connected.get("/api/v1/ingestion/history")
    assert res.status_code == 200
    data = res.json()
    assert data["runs"][0]["run_uuid"] == "test-run-123"


def test_post_ingestion_run_rejects_invalid_limit(client_db_connected: TestClient) -> None:
    res = client_db_connected.post(
        "/api/v1/ingestion/run",
        json={"dataset_key": "world_bank_procurement_notices_ds00979", "limit": 5},
    )
    assert res.status_code == 422


def test_post_ingestion_run_conflict_when_already_running(client_db_connected: TestClient) -> None:
    with patch("app.api.routes.ingestion.is_ingestion_running", return_value=True):
        res = client_db_connected.post(
            "/api/v1/ingestion/run",
            json={"dataset_key": "world_bank_procurement_notices_ds00979", "limit": 500},
        )
    assert res.status_code == 409


def test_post_ingestion_run_returns_503_when_db_offline(client_db_disconnected: TestClient) -> None:
    with (
        patch("app.api.routes.ingestion.is_ingestion_running", return_value=False),
        patch(
            "app.api.routes.ingestion.check_database_health",
            return_value={"connected": False, "status": "disconnected", "detail": "down"},
        ),
    ):
        res = client_db_disconnected.post(
            "/api/v1/ingestion/run",
            json={"dataset_key": "world_bank_procurement_notices_ds00979", "limit": 500},
        )
    assert res.status_code == 503


def test_post_ingestion_run_accepts_valid_request(client_db_connected: TestClient) -> None:
    with (
        patch("app.api.routes.ingestion.is_ingestion_running", return_value=False),
        patch(
            "app.api.routes.ingestion.check_database_health",
            return_value={"connected": True, "status": "connected", "detail": "ok"},
        ),
        patch("app.api.routes.ingestion.execute_ingestion_pipeline"),
    ):
        res = client_db_connected.post(
            "/api/v1/ingestion/run",
            json={"dataset_key": "world_bank_procurement_notices_ds00979", "limit": 500},
        )
    assert res.status_code == 202
    data = res.json()
    assert data["status"] == "accepted"
    assert "run_uuid" in data
