# V3.0 Exploratory Data Analysis Report — CivicSpend AI

## 1. Data Source & Scope
- **Dataset**: World Bank Procurement Notices (`DS00979`, Resource `RS00909`)
- **Portal URL**: https://financesone.worldbank.org/procurement-notice/DS00979
- **Sample Window**: `2026-11-30` to `2026-12-16` (**2,000** authentic records)
- **Important Scope Note**: `DS00979` tracks procurement notices (contract awards, invitations for bids, expressions of interest) and **does not contain monetary contract award amounts**.

## 2. Dataset Overview
- **Total Procurement Notices**: `2,000`
- **Unique Projects**: `564`
- **Specified Countries Represented**: `118` (218 records have `Unspecified` country)
- **Specified World Bank Regions**: `7` (218 records have `Unspecified` region)
- **Specified Primary Sectors**: `52` (597 records have `Unspecified` sector)
- **Notice Types**: `5`
- **Procurement Methods**: `9` (plus 4 `Unspecified`)

## 3. Data Cleaning & Flagged Records Investigation
- **Original Records**: `2,000`
- **Cleaned Records**: `2,000` (`data/processed/cleaned_procurement_data.csv`)
- **Excluded Records**: `0` (`data/processed/excluded_procurement_records.csv`)
- **Flagged for Investigation**: `418` (`data/processed/investigation_procurement_records.csv`)
  - **`1` genuine date-relationship anomaly**: `source_record_id = 486626` (`project_id = P181250`, `Request for Expression of Interest`) has `publication_date = 2026-12-13` and `deadline_date = 2026-12-11` (`-2` days).
  - **`417` active bidding-window notices (`> 0` days)**: `231` REOI, `185` IFB, and `1` Invitation for Prequalification notices have normal submission windows (`mean = 23.48` days, `median = 21.0` days, `Q1 = 14.0`, `Q3 = 33.0`, `max = 83.0`). They were mechanically flagged by the global 1.5*IQR rule only because `1,582` notices (`79.1%`, including all `1,488` Contract Awards) have `0`-day durations, collapsing global `Q1 = Q3 = 0.0`. These 417 records are **valid** bidding notices, not data errors, and are preserved in both `cleaned_procurement_data.csv` and PostgreSQL `procurement_staging`.

## 4. Key Analytical Breakdown
- **Top Regions**: Western and Central Africa (`472`), Eastern and Southern Africa (`433`), Europe and Central Asia (`242`), South Asia (`227`).
- **Top Specified Countries**: India (`128`), Nigeria (`81`), Ethiopia (`60`), Sri Lanka (`57`), Indonesia (`56`). *(Note: World Bank also places regional labels such as `Western and Central Africa` (`123`) in `country_name` for multi-country projects.)*
- **Dominant Notice Type**: `Contract Award` (`1,488`, 74.4%), followed by `Invitation for Bids` (`260`, 13.0%) and `Request for Expression of Interest` (`247`, 12.35%).
- **Top Procurement Methods**: `Request for Bids` (`619`), `Request for Quotations` (`608`), `Direct Selection` (`304`).
- **Deadline Duration (1,999 valid non-negative records)**: Mean `4.90` days (95% CI `[4.39, 5.41]`), Median `0.0` days, Max `83` days.

## 5. Reproducibility
```powershell
python scripts/clean_data.py
python scripts/generate_statistics.py
python scripts/generate_eda.py
```
