# Data Quality Report — CivicSpend AI (V2.0)

Generated from `data/metadata/validation_report.json` and `data/metadata/dataset_profile.json`.

## Execution Summary

- **Source File**: `data/raw/world_bank_procurement_notices_ds00979.json`
- **Processing Timestamp (UTC)**: `2026-12-19T15:41:54.879413+00:00`
- **Total Records Examined**: `2,000`
- **Valid Records**: `2,000` (`100.0%`)
- **Invalid / Rejected Records**: `0`
- **Duplicate Records (`id`)**: `0`
- **Invalid Dates**: `0`
- **Invalid Numerical Values**: `0`

## Six-Dimension Quality Assessment

1. **Completeness**:
   - Core identifiers (`id`, `project_id`, `url`), `notice_type`, `publication_date`, and `deadline_date` are **100% complete** (`0` missing values).
   - Source-level missingness exists in `sector` (`597` / `29.85%`), `country_code` (`497` / `24.85%`), `country_name` (`218` / `10.90%`), `region` (`218` / `10.90%`), `bid_description` (`4` / `0.20%`), `procurement_category` (`4` / `0.20%`), and `procurement_method` (`4` / `0.20%`).
2. **Validity**:
   - All `2,000` records passed required-column presence, positive integer `id`, non-empty `project_id` / `notice_type`, and date parsing (`%d-%b-%Y`).
3. **Consistency**:
   - Raw `DD-Mon-YYYY` dates are standardized to ISO `YYYY-MM-DD` in `data/processed/world_bank_ds00979_valid.csv`.
4. **Uniqueness**:
   - `2,000` unique `id` values and `0` exact duplicate rows were found.
5. **Data Type Correctness**:
   - `id`, `publication___fiscal_year`, and `publication___calendar_year` validated cleanly as integers.
6. **Accuracy vs. Structural Validation**:
   - **Important Distinction**: Passing automated structural and type validation confirms that records conform to expected schemas and formats. It does **not** independently verify factual accuracy of procurement descriptions or dates against external borrower audit records; factual accuracy relies on the authoritative World Bank Finances One source.
