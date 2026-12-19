"""Pydantic schemas for dataset registry, status, and ingestion endpoints."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class DatasetInfo(BaseModel):
    """Registered dataset summary."""

    dataset_key: str
    name: str
    source_name: str
    source_url: str
    license_name: str
    file_format: str
    remote_record_count: int | None = None
    last_downloaded_file: str | None = None
    last_download_at: datetime | None = None
    available_locally: bool = False


class DatasetListResponse(BaseModel):
    """Response for GET /api/v1/datasets."""

    database_connected: bool
    datasets: list[DatasetInfo]


class ValidationSummary(BaseModel):
    """Validation metrics from data/metadata/validation_report.json."""

    processed_at: str | None = None
    total_records_examined: int = 0
    valid_records: int = 0
    invalid_or_rejected_records: int = 0
    duplicate_records: int = 0
    invalid_dates: int = 0
    invalid_numerical_values: int = 0


class IngestionRunItem(BaseModel):
    """Single ingestion run record."""

    run_uuid: str
    dataset_key: str | None = None
    status: str
    source_file: str | None = None
    total_examined: int = 0
    valid_records: int = 0
    rejected_records: int = 0
    inserted_records: int = 0
    skipped_duplicates: int = 0
    error_message: str | None = None
    started_at: datetime
    completed_at: datetime | None = None


class DatasetStatusResponse(BaseModel):
    """Response for GET /api/v1/datasets/status."""

    database_connected: bool
    raw_file_available: bool
    processed_file_available: bool
    total_imported_records: int = 0
    last_ingestion: IngestionRunItem | None = None
    validation_summary: ValidationSummary | None = None


class IngestionHistoryResponse(BaseModel):
    """Response for GET /api/v1/ingestion/history."""

    database_connected: bool
    runs: list[IngestionRunItem]


class IngestionRunRequest(BaseModel):
    """Validated payload for POST /api/v1/ingestion/run."""

    dataset_key: Literal["world_bank_procurement_notices_ds00979"] = (
        "world_bank_procurement_notices_ds00979"
    )
    limit: int = Field(default=2000, ge=100, le=50000)
    force_download: bool = False
    allow_reingest: bool = False


class IngestionRunAcceptedResponse(BaseModel):
    """Response for accepted background ingestion job."""

    status: str
    message: str
    run_uuid: str
    dataset_key: str
