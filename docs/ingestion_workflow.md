# Ingestion Workflow — CivicSpend AI (V2.0)

## Step-by-Step Execution

1. **Download Authentic Data**:
   ```powershell
   python scripts/download_data.py --limit 2000 --batch-size 500
   ```
   - Skips download if `data/raw/world_bank_procurement_notices_ds00979.json` already exists and matches `data/metadata/download_metadata.json` SHA-256 (use `--force` to override).

2. **Inspect Raw Data**:
   ```powershell
   python scripts/inspect_data.py
   ```
   - Generates `data/metadata/dataset_profile.json` with column types, missingness, and duplicate counts.

3. **Validate & Separate Records**:
   ```powershell
   python scripts/validate_data.py
   ```
   - Writes valid standardized rows to `data/processed/world_bank_ds00979_valid.csv`.
   - Writes rejected rows with `rejection_reason` to `data/rejected/world_bank_ds00979_rejected.csv`.
   - Writes quality metrics to `data/metadata/validation_report.json`.

4. **Ingest into PostgreSQL**:
   ```powershell
   python scripts/ingest_data.py
   ```
   - Idempotent: checks `ingestion_runs` for an already-completed run with the same `file_sha256` and uses `ON CONFLICT DO NOTHING` on `(dataset_id, source_record_id)` in `procurement_staging`.
   - Wraps batch inserts in transactions with automatic rollback on database errors.
