"""Automated tests for V2.0 data acquisition, inspection, validation, and ingestion.

Note: Synthetic test fixtures are used strictly inside this test module and
never enter the real procurement dataset or production database.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import httpx
import pandas as pd
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.models.procurement import DatasetMetadata, IngestionRun, ProcurementStaging
from scripts.download_data import compute_sha256, download_dataset
from scripts.ingest_data import ingest_validated_dataset
from scripts.inspect_data import detect_file_format, inspect_dataframe
from scripts.validate_data import is_valid_monetary_value, validate_dataframe


def _sample_records() -> list[dict]:
    return [
        {
            "id": 1001,
            "project_id": "P100001",
            "project_name": "Sample Water Supply",
            "bid_description": "Pump procurement",
            "country_code": "KE",
            "country_name": "Kenya",
            "region": "Eastern and Southern Africa",
            "sector": "Water Supply",
            "notice_type": "Invitation for Bids",
            "procurement_category": "Goods",
            "procurement_method": "Request for Bids",
            "publication_date": "10-Nov-2026",
            "deadline_date": "10-Dec-2026",
            "publication___fiscal_year": 2027,
            "publication___calendar_year": 2026,
            "url": "https://projects.worldbank.org/en/projects-operations/procurement-detail/OP00001001",
        },
        {
            "id": 1002,
            "project_id": "P100002",
            "project_name": "Sample Road Rehabilitation",
            "bid_description": None,
            "country_code": None,
            "country_name": "Peru",
            "region": "Latin America And Caribbean",
            "sector": None,
            "notice_type": "Contract Award",
            "procurement_category": "Works",
            "procurement_method": "Direct Selection",
            "publication_date": "15-Nov-2026",
            "deadline_date": None,
            "publication___fiscal_year": 2027,
            "publication___calendar_year": 2026,
            "url": "https://projects.worldbank.org/en/projects-operations/procurement-detail/OP00001002",
        },
    ]


def test_detect_file_format_and_missing_file(tmp_path: Path) -> None:
    json_file = tmp_path / "sample.json"
    json_file.write_text("[]", encoding="utf-8")
    csv_file = tmp_path / "sample.csv"
    csv_file.write_text("id\n1\n", encoding="utf-8")
    bad_file = tmp_path / "sample.parquet"
    bad_file.write_text("x", encoding="utf-8")

    assert detect_file_format(json_file) == "json"
    assert detect_file_format(csv_file) == "csv"
    with pytest.raises(ValueError):
        detect_file_format(bad_file)
    with pytest.raises(FileNotFoundError):
        detect_file_format(tmp_path / "missing.json")


def test_inspect_dataframe_counts_missing_and_duplicates() -> None:
    records = _sample_records()
    records.append(dict(records[0]))  # exact duplicate
    df = pd.DataFrame(records)

    profile = inspect_dataframe(df, "json", "fixture.json")
    assert profile["total_records"] == 3
    assert profile["duplicate_full_rows"] == 1
    assert profile["duplicate_id_rows"] == 1
    col_map = {c["name"]: c for c in profile["columns"]}
    assert col_map["country_code"]["missing_count"] == 1


def test_validate_dataframe_separates_invalid_and_duplicate_records() -> None:
    records = _sample_records()
    # Duplicate ID
    records.append(dict(records[0]))
    # Invalid date & missing project_id
    bad = dict(records[1])
    bad["id"] = 1003
    bad["project_id"] = ""
    bad["publication_date"] = "not-a-date"
    records.append(bad)

    df = pd.DataFrame(records)
    valid_df, rejected_df, report = validate_dataframe(df, source_name="fixture.json")

    assert report["total_records_examined"] == 4
    assert report["valid_records"] == 2
    assert report["invalid_or_rejected_records"] == 2
    assert report["duplicate_records"] == 1
    assert report["invalid_dates"] == 1
    assert len(valid_df) == 2
    assert len(rejected_df) == 2
    assert "duplicate_source_record_id" in rejected_df["rejection_reason"].tolist()
    assert any("invalid_or_missing_publication_date" in r for r in rejected_df["rejection_reason"])
    # Transformation: date normalized to ISO
    assert valid_df.iloc[0]["publication_date"] == "2026-11-10"


def test_monetary_validator_helper() -> None:
    assert is_valid_monetary_value("1,250.50") is True
    assert is_valid_monetary_value(-10) is False
    assert is_valid_monetary_value("invalid") is False


def test_ingest_and_duplicate_protection(tmp_path: Path) -> None:
    df = pd.DataFrame(_sample_records())
    valid_df, _, report = validate_dataframe(df, source_name="fixture.json")

    valid_csv = tmp_path / "valid.csv"
    report_json = tmp_path / "report.json"
    meta_json = tmp_path / "download_meta.json"
    valid_df.to_csv(valid_csv, index=False, encoding="utf-8")
    report_json.write_text(json.dumps(report), encoding="utf-8")
    meta_json.write_text(
        json.dumps(
            {
                "dataset_key": "world_bank_procurement_notices_ds00979",
                "name": "World Bank Procurement Notices (DS00979)",
                "source_name": "World Bank Finances One",
                "source_url": "https://financesone.worldbank.org/procurement-notice/DS00979",
                "license_name": "CC BY 4.0",
                "file_format": "json",
                "file_name": "fixture.json",
                "sha256": compute_sha256(valid_csv),
                "remote_record_count": 2,
            }
        ),
        encoding="utf-8",
    )

    sqlite_engine = create_engine(f"sqlite:///{tmp_path / 'test_civic.db'}")

    first = ingest_validated_dataset(
        valid_csv_path=valid_csv,
        download_meta_path=meta_json,
        validation_report_path=report_json,
        target_engine=sqlite_engine,
    )
    assert first["status"] == "completed"
    assert first["inserted_records"] == 2
    assert first["skipped_duplicates"] == 0

    # Second run with identical SHA-256 must skip duplicate ingestion
    second = ingest_validated_dataset(
        valid_csv_path=valid_csv,
        download_meta_path=meta_json,
        validation_report_path=report_json,
        target_engine=sqlite_engine,
    )
    assert second["status"] == "skipped_duplicate"
    assert second["inserted_records"] == 0

    with Session(sqlite_engine) as session:
        assert len(session.scalars(select(DatasetMetadata)).all()) == 1
        assert len(session.scalars(select(IngestionRun)).all()) == 2
        assert len(session.scalars(select(ProcurementStaging)).all()) == 2

    sqlite_engine.dispose()


def test_download_handles_network_timeout(tmp_path: Path) -> None:
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.get.side_effect = httpx.TimeoutException("timed out")

    with patch("scripts.download_data.httpx.Client", return_value=mock_client):
        with pytest.raises(httpx.TimeoutException):
            download_dataset(
                limit=10,
                batch_size=10,
                force=True,
                output_dir=tmp_path / "raw",
                metadata_dir=tmp_path / "meta",
            )
