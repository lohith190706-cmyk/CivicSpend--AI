"""Ingest validated procurement records into PostgreSQL with full provenance.

Usage:
    python scripts/ingest_data.py [--batch-size 500] [--allow-reingest]
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import Engine, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.base import Base
from app.database.session import engine as default_engine
from app.models.procurement import DatasetMetadata, IngestionRun, ProcurementStaging
from scripts.download_data import (
    DATASET_KEY,
    DATASET_NAME,
    LICENSE_NAME,
    LICENSE_URL,
    PORTAL_URL,
    SOURCE_NAME,
    compute_sha256,
)

DEFAULT_VALID_CSV = PROJECT_ROOT / "data" / "processed" / "world_bank_ds00979_valid.csv"
DEFAULT_DOWNLOAD_META = PROJECT_ROOT / "data" / "metadata" / "download_metadata.json"
DEFAULT_VALIDATION_REPORT = PROJECT_ROOT / "data" / "metadata" / "validation_report.json"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("ingest_data")


def _parse_iso_date(value: Any) -> date | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if not text or text.lower() in ("nan", "none", "null"):
        return None
    return date.fromisoformat(text[:10])


def _parse_opt_int(value: Any) -> int | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return None


def _clean_opt_str(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    return text if text and text.lower() not in ("nan", "none", "null") else None


def ingest_validated_dataset(
    valid_csv_path: Path = DEFAULT_VALID_CSV,
    download_meta_path: Path = DEFAULT_DOWNLOAD_META,
    validation_report_path: Path = DEFAULT_VALIDATION_REPORT,
    batch_size: int = 500,
    allow_reingest: bool = False,
    target_engine: Engine | None = None,
) -> dict[str, Any]:
    """Ingest validated procurement CSV into PostgreSQL inside safe transactions."""
    if not valid_csv_path.exists():
        raise FileNotFoundError(f"Validated CSV not found: {valid_csv_path}")

    db_engine = target_engine or default_engine
    Base.metadata.create_all(bind=db_engine)
    SessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)

    download_meta: dict[str, Any] = {}
    if download_meta_path.exists():
        download_meta = json.loads(download_meta_path.read_text(encoding="utf-8"))

    validation_report: dict[str, Any] = {}
    if validation_report_path.exists():
        validation_report = json.loads(validation_report_path.read_text(encoding="utf-8"))

    file_sha256 = download_meta.get("sha256") or compute_sha256(valid_csv_path)
    downloaded_at_raw = download_meta.get("downloaded_at")
    downloaded_at = (
        datetime.fromisoformat(downloaded_at_raw)
        if downloaded_at_raw
        else datetime.now(timezone.utc)
    )

    df = pd.read_csv(valid_csv_path, encoding="utf-8", low_memory=False)
    total_examined = int(validation_report.get("total_records_examined", len(df)))
    valid_count = int(validation_report.get("valid_records", len(df)))
    rejected_count = int(validation_report.get("invalid_or_rejected_records", 0))

    session: Session = SessionFactory()
    run: IngestionRun | None = None
    try:
        dataset = session.scalar(
            select(DatasetMetadata).where(DatasetMetadata.dataset_key == DATASET_KEY)
        )
        if dataset is None:
            dataset = DatasetMetadata(
                dataset_key=DATASET_KEY,
                name=download_meta.get("name", DATASET_NAME),
                source_name=download_meta.get("source_name", SOURCE_NAME),
                source_url=download_meta.get("source_url", PORTAL_URL),
                license_name=download_meta.get("license_name", LICENSE_NAME),
                license_url=download_meta.get("license_url", LICENSE_URL),
                file_format=download_meta.get("file_format", "json"),
                description="Authentic World Bank procurement tender notices, RFIs, and contract notices.",
                remote_record_count=download_meta.get("remote_record_count"),
                last_downloaded_file=download_meta.get("file_name", valid_csv_path.name),
                last_file_sha256=file_sha256,
                last_download_at=downloaded_at,
            )
            session.add(dataset)
            session.flush()
        else:
            dataset.remote_record_count = download_meta.get("remote_record_count", dataset.remote_record_count)
            dataset.last_downloaded_file = download_meta.get("file_name", valid_csv_path.name)
            dataset.last_file_sha256 = file_sha256
            dataset.last_download_at = downloaded_at

        if not allow_reingest:
            prior = session.scalar(
                select(IngestionRun).where(
                    IngestionRun.dataset_id == dataset.id,
                    IngestionRun.file_sha256 == file_sha256,
                    IngestionRun.status == "completed",
                )
            )
            if prior is not None:
                logger.info(
                    "File SHA-256 %s already ingested in run %s. Skipping duplicate ingestion.",
                    file_sha256[:12],
                    prior.run_uuid,
                )
                skipped_run = IngestionRun(
                    dataset_id=dataset.id,
                    run_uuid=str(uuid.uuid4()),
                    status="skipped_duplicate",
                    source_file=valid_csv_path.name,
                    file_sha256=file_sha256,
                    total_examined=total_examined,
                    valid_records=valid_count,
                    rejected_records=rejected_count,
                    inserted_records=0,
                    skipped_duplicates=len(df),
                    completed_at=datetime.now(timezone.utc),
                )
                session.add(skipped_run)
                session.commit()
                return {
                    "status": "skipped_duplicate",
                    "run_uuid": skipped_run.run_uuid,
                    "inserted_records": 0,
                    "skipped_duplicates": len(df),
                }

        run = IngestionRun(
            dataset_id=dataset.id,
            run_uuid=str(uuid.uuid4()),
            status="running",
            source_file=valid_csv_path.name,
            file_sha256=file_sha256,
            total_examined=total_examined,
            valid_records=valid_count,
            rejected_records=rejected_count,
        )
        session.add(run)
        session.commit()

        inserted_total = 0
        skipped_total = 0
        now_utc = datetime.now(timezone.utc)
        records = df.to_dict(orient="records")
        dialect_name = db_engine.dialect.name

        for start in range(0, len(records), batch_size):
            chunk = records[start : start + batch_size]
            rows_to_insert: list[dict[str, Any]] = []
            for row in chunk:
                rec_id = _parse_opt_int(row.get("source_record_id"))
                if rec_id is None:
                    continue
                rows_to_insert.append(
                    {
                        "dataset_id": dataset.id,
                        "ingestion_run_id": run.id,
                        "source_record_id": rec_id,
                        "project_id": _clean_opt_str(row.get("project_id")),
                        "project_name": _clean_opt_str(row.get("project_name")),
                        "bid_description": _clean_opt_str(row.get("bid_description")),
                        "country_code": _clean_opt_str(row.get("country_code")),
                        "country_name": _clean_opt_str(row.get("country_name")),
                        "region": _clean_opt_str(row.get("region")),
                        "sector": _clean_opt_str(row.get("sector")),
                        "notice_type": _clean_opt_str(row.get("notice_type")),
                        "procurement_category": _clean_opt_str(row.get("procurement_category")),
                        "procurement_method": _clean_opt_str(row.get("procurement_method")),
                        "publication_date": _parse_iso_date(row.get("publication_date")),
                        "deadline_date": _parse_iso_date(row.get("deadline_date")),
                        "publication_fiscal_year": _parse_opt_int(row.get("publication_fiscal_year")),
                        "publication_calendar_year": _parse_opt_int(row.get("publication_calendar_year")),
                        "source_url": _clean_opt_str(row.get("source_url")),
                        "raw_payload": None,
                        "downloaded_at": downloaded_at,
                        "ingested_at": now_utc,
                    }
                )

            if not rows_to_insert:
                continue

            if dialect_name == "postgresql":
                stmt = (
                    pg_insert(ProcurementStaging)
                    .values(rows_to_insert)
                    .on_conflict_do_nothing(constraint="uq_staging_dataset_source_record")
                    .returning(ProcurementStaging.source_record_id)
                )
                inserted_ids = session.execute(stmt).scalars().all()
                inserted_batch = len(inserted_ids)
                inserted_total += inserted_batch
                skipped_total += len(rows_to_insert) - inserted_batch
            else:
                existing_ids = set(
                    session.scalars(
                        select(ProcurementStaging.source_record_id).where(
                            ProcurementStaging.dataset_id == dataset.id,
                            ProcurementStaging.source_record_id.in_(
                                [r["source_record_id"] for r in rows_to_insert]
                            ),
                        )
                    ).all()
                )
                fresh_rows = [r for r in rows_to_insert if r["source_record_id"] not in existing_ids]
                if fresh_rows:
                    session.bulk_insert_mappings(ProcurementStaging, fresh_rows)
                inserted_total += len(fresh_rows)
                skipped_total += len(rows_to_insert) - len(fresh_rows)

            session.commit()

        run.status = "completed"
        run.inserted_records = inserted_total
        run.skipped_duplicates = skipped_total
        run.completed_at = datetime.now(timezone.utc)
        session.commit()

        logger.info(
            "Ingestion run %s completed: inserted=%d skipped_duplicates=%d",
            run.run_uuid,
            inserted_total,
            skipped_total,
        )
        return {
            "status": "completed",
            "run_uuid": run.run_uuid,
            "inserted_records": inserted_total,
            "skipped_duplicates": skipped_total,
        }
    except SQLAlchemyError as exc:
        session.rollback()
        logger.error("Database error during ingestion: %s", type(exc).__name__)
        if run is not None and run.id is not None:
            try:
                run.status = "failed"
                run.error_message = f"Database error: {type(exc).__name__}"
                run.completed_at = datetime.now(timezone.utc)
                session.commit()
            except SQLAlchemyError:
                session.rollback()
        raise
    finally:
        session.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest validated procurement data into PostgreSQL.")
    parser.add_argument("--valid-csv", type=Path, default=DEFAULT_VALID_CSV)
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--allow-reingest", action="store_true")
    args = parser.parse_args()

    try:
        ingest_validated_dataset(
            valid_csv_path=args.valid_csv,
            batch_size=args.batch_size,
            allow_reingest=args.allow_reingest,
        )
        return 0
    except Exception as exc:
        logger.error("Ingestion failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
