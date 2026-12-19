"""Service layer for dataset registry, status, and controlled ingestion execution."""

import json
import logging
import sys
import threading
import uuid
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from app.database.session import SessionLocal, check_database_health
from app.models.procurement import DatasetMetadata, IngestionRun, ProcurementStaging
from app.schemas.datasets import (
    DatasetInfo,
    DatasetListResponse,
    DatasetStatusResponse,
    IngestionHistoryResponse,
    IngestionRunItem,
    IngestionRunRequest,
    ValidationSummary,
)

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
RAW_FILE = PROJECT_ROOT / "data" / "raw" / "world_bank_procurement_notices_ds00979.json"
PROCESSED_FILE = PROJECT_ROOT / "data" / "processed" / "world_bank_ds00979_valid.csv"
DOWNLOAD_META_FILE = PROJECT_ROOT / "data" / "metadata" / "download_metadata.json"
VALIDATION_REPORT_FILE = PROJECT_ROOT / "data" / "metadata" / "validation_report.json"

_ingestion_lock = threading.Lock()
_active_run_uuid: str | None = None


def _read_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.warning("Failed to parse %s: %s", path.name, exc)
        return None


def is_ingestion_running() -> bool:
    """Check in-memory lock or DB for an active ingestion run."""
    if _active_run_uuid is not None:
        return True
    db_health = check_database_health()
    if not db_health["connected"]:
        return False
    session = SessionLocal()
    try:
        active = session.scalar(
            select(IngestionRun.id).where(IngestionRun.status == "running").limit(1)
        )
        return active is not None
    except SQLAlchemyError:
        return False
    finally:
        session.close()


def list_datasets() -> DatasetListResponse:
    """Return registered datasets from PostgreSQL or local metadata fallback."""
    db_health = check_database_health()
    local_meta = _read_json_if_exists(DOWNLOAD_META_FILE)
    local_available = RAW_FILE.exists()

    if db_health["connected"]:
        session = SessionLocal()
        try:
            rows = session.scalars(select(DatasetMetadata).order_by(DatasetMetadata.id)).all()
            if rows:
                return DatasetListResponse(
                    database_connected=True,
                    datasets=[
                        DatasetInfo(
                            dataset_key=row.dataset_key,
                            name=row.name,
                            source_name=row.source_name,
                            source_url=row.source_url,
                            license_name=row.license_name,
                            file_format=row.file_format,
                            remote_record_count=row.remote_record_count,
                            last_downloaded_file=row.last_downloaded_file,
                            last_download_at=row.last_download_at,
                            available_locally=local_available,
                        )
                        for row in rows
                    ],
                )
        except SQLAlchemyError as exc:
            logger.warning("Failed to query dataset_metadata: %s", type(exc).__name__)
        finally:
            session.close()

    datasets: list[DatasetInfo] = []
    if local_meta:
        datasets.append(
            DatasetInfo(
                dataset_key=local_meta.get("dataset_key", "world_bank_procurement_notices_ds00979"),
                name=local_meta.get("name", "World Bank Procurement Notices (DS00979)"),
                source_name=local_meta.get("source_name", "World Bank Finances One"),
                source_url=local_meta.get(
                    "source_url", "https://financesone.worldbank.org/procurement-notice/DS00979"
                ),
                license_name=local_meta.get("license_name", "CC BY 4.0"),
                file_format=local_meta.get("file_format", "json"),
                remote_record_count=local_meta.get("remote_record_count"),
                last_downloaded_file=local_meta.get("file_name"),
                last_download_at=local_meta.get("downloaded_at"),
                available_locally=local_available,
            )
        )
    return DatasetListResponse(database_connected=db_health["connected"], datasets=datasets)


def get_dataset_status() -> DatasetStatusResponse:
    """Return local file availability, validation summary, and PostgreSQL ingestion status."""
    db_health = check_database_health()
    report_data = _read_json_if_exists(VALIDATION_REPORT_FILE)
    validation_summary = (
        ValidationSummary(
            processed_at=report_data.get("processed_at"),
            total_records_examined=report_data.get("total_records_examined", 0),
            valid_records=report_data.get("valid_records", 0),
            invalid_or_rejected_records=report_data.get("invalid_or_rejected_records", 0),
            duplicate_records=report_data.get("duplicate_records", 0),
            invalid_dates=report_data.get("invalid_dates", 0),
            invalid_numerical_values=report_data.get("invalid_numerical_values", 0),
        )
        if report_data
        else None
    )

    total_imported = 0
    last_ingestion: IngestionRunItem | None = None

    if db_health["connected"]:
        session = SessionLocal()
        try:
            total_imported = int(
                session.scalar(select(func.count(ProcurementStaging.id))) or 0
            )
            latest_run = session.scalar(
                select(IngestionRun).order_by(IngestionRun.started_at.desc()).limit(1)
            )
            if latest_run is not None:
                last_ingestion = IngestionRunItem(
                    run_uuid=latest_run.run_uuid,
                    status=latest_run.status,
                    source_file=latest_run.source_file,
                    total_examined=latest_run.total_examined,
                    valid_records=latest_run.valid_records,
                    rejected_records=latest_run.rejected_records,
                    inserted_records=latest_run.inserted_records,
                    skipped_duplicates=latest_run.skipped_duplicates,
                    error_message=latest_run.error_message,
                    started_at=latest_run.started_at,
                    completed_at=latest_run.completed_at,
                )
        except SQLAlchemyError as exc:
            logger.warning("Failed to query dataset status: %s", type(exc).__name__)
        finally:
            session.close()

    return DatasetStatusResponse(
        database_connected=db_health["connected"],
        raw_file_available=RAW_FILE.exists(),
        processed_file_available=PROCESSED_FILE.exists(),
        total_imported_records=total_imported,
        last_ingestion=last_ingestion,
        validation_summary=validation_summary,
    )


def get_ingestion_history(limit: int = 20) -> IngestionHistoryResponse:
    """Return recent ingestion runs from PostgreSQL."""
    db_health = check_database_health()
    if not db_health["connected"]:
        return IngestionHistoryResponse(database_connected=False, runs=[])

    session = SessionLocal()
    try:
        rows = session.scalars(
            select(IngestionRun).order_by(IngestionRun.started_at.desc()).limit(limit)
        ).all()
        return IngestionHistoryResponse(
            database_connected=True,
            runs=[
                IngestionRunItem(
                    run_uuid=row.run_uuid,
                    status=row.status,
                    source_file=row.source_file,
                    total_examined=row.total_examined,
                    valid_records=row.valid_records,
                    rejected_records=row.rejected_records,
                    inserted_records=row.inserted_records,
                    skipped_duplicates=row.skipped_duplicates,
                    error_message=row.error_message,
                    started_at=row.started_at,
                    completed_at=row.completed_at,
                )
                for row in rows
            ],
        )
    except SQLAlchemyError as exc:
        logger.warning("Failed to query ingestion_runs: %s", type(exc).__name__)
        return IngestionHistoryResponse(database_connected=False, runs=[])
    finally:
        session.close()


def execute_ingestion_pipeline(request: IngestionRunRequest, run_uuid: str) -> None:
    """Background worker running download -> inspect -> validate -> ingest."""
    global _active_run_uuid
    if str(PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT))

    from scripts.download_data import download_dataset
    from scripts.ingest_data import ingest_validated_dataset
    from scripts.inspect_data import inspect_file
    from scripts.validate_data import validate_file

    with _ingestion_lock:
        _active_run_uuid = run_uuid
        try:
            logger.info("Starting background ingestion pipeline run_uuid=%s", run_uuid)
            download_dataset(limit=request.limit, force=request.force_download)
            inspect_file()
            validate_file()
            ingest_validated_dataset(allow_reingest=request.allow_reingest)
            logger.info("Completed background ingestion pipeline run_uuid=%s", run_uuid)
        except Exception as exc:
            logger.error("Background ingestion pipeline failed (run_uuid=%s): %s", run_uuid, exc)
        finally:
            _active_run_uuid = None


def reserve_run_uuid() -> str:
    """Generate a unique run identifier for an accepted background job."""
    return str(uuid.uuid4())
