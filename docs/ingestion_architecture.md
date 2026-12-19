# Ingestion Architecture — CivicSpend AI (V2.0)

## Pipeline Architecture

```mermaid
flowchart LR
    WB["World Bank Finances One API\n(DS00979 / RS00909)"] -->|"scripts/download_data.py\n(httpx + SHA-256)"| RAW["data/raw/\nOriginal JSON + metadata"]
    RAW -->|"scripts/inspect_data.py"| PROF["data/metadata/dataset_profile.json"]
    RAW -->|"scripts/validate_data.py"| VAL{"Schema & Type\nValidation"}
    VAL -->|"Valid"| PROC["data/processed/\nStandardized CSV"]
    VAL -->|"Invalid / Duplicate"| REJ["data/rejected/\nRejected CSV + reasons"]
    VAL --> REP["data/metadata/validation_report.json"]
    PROC -->|"scripts/ingest_data.py\n(Batch SQLAlchemy)"| PG[("PostgreSQL\ndataset_metadata\ningestion_runs\nprocurement_staging")]
    API["FastAPI Backend\n(/api/v1/datasets, /ingestion/*)"] <--> PG
    UI["Streamlit UI\n(Data Management Page)"] --> API
```

## Database Tables

1. **`dataset_metadata`**: Stores dataset provenance, source URL, license, remote record count, and SHA-256 of the latest downloaded file.
2. **`ingestion_runs`**: Records every ingestion execution (`run_uuid`, `status`, `file_sha256`, examined/valid/rejected/inserted/skipped counts, timestamps, and error details).
3. **`procurement_staging`**: Stores validated records with `UniqueConstraint(dataset_id, source_record_id)` (`uq_staging_dataset_source_record`) and indexes on `project_id`, `country_code`, `notice_type`, and `publication_date`.
