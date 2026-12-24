# CivicSpend AI V4.0 — SQL Query Documentation

All **27** queries across 8 SQL modules were executed against PostgreSQL 17.12 (`civicspend`, user `civicspend_app`).

## 1. `01_database_exploration.sql` (Q1.1–Q1.3)
- **Business Question**: What is the overall scope, completeness, and ingestion provenance of `procurement_staging`?
- **SQL Concepts**: `JOIN`, `COUNT(DISTINCT ...)`, `FILTER (WHERE ...)`, `split_part`, `MIN`/`MAX`.
- **Observed Results**: `2,000` notices, `564` unique projects, `118` specified countries, `7` specified regions, `52` primary sectors, `5` notice types, `9` procurement methods (`2026-11-30` to `2026-12-16`). Missingness: `sector` `597` (`29.85%`), `country_code` `497` (`24.85%`), `country_name` `218` (`10.90%`), `region` `218` (`10.90%`), `deadline_date` `0`.
- **Limitations**: `country_name` contains regional labels (e.g., `Western and Central Africa`) for multi-country projects.

## 2. `02_country_analytics.sql` (Q2.1–Q2.4)
- **Business Question**: Which countries generate the highest notice volume, and how do their methods and notice types differ?
- **SQL Concepts**: `COALESCE`, window `SUM(COUNT(*)) OVER ()`, CTEs (`WITH top_countries AS ...`), `CASE WHEN` conditional aggregation.
- **Observed Results**: Top specified countries: `India` (`128`, `6.40%`), `Western and Central Africa` (`123`, `6.15%`), `Nigeria` (`81`, `4.05%`), `Eastern and Southern Africa` (`70`, `3.50%`), `Ethiopia` (`60`, `3.00%`). In `India`, `70` notices are `Contract Award` and `56` are `Invitation for Bids`.
- **Limitations**: `218` notices (`10.90%`) have `NULL` country names and are excluded from Top-10 specified rankings.

## 3. `03_sector_analytics.sql` (Q3.1–Q3.4)
- **Business Question**: Which primary sectors dominate procurement activity, and how do sectors intersect with top countries and methods?
- **SQL Concepts**: `split_part(sector, ';', 1)`, multi-CTE intersection (`top_countries` × `top_sectors`), `GROUP BY`.
- **Observed Results**: `597` notices (`29.85%`) are `Unspecified`. Top specified primary sectors: `Social Protection` (`129`), `Other Water Supply, Sanitation and Waste Management` (`98`), `Public Administration - Agriculture, Fishing & Forestry` (`88`), `Rural and Inter-Urban Roads` (`86`), `Sub-National Government` (`79`).
- **Limitations**: Using only the first semicolon-delimited tag simplifies multi-sector projects.

## 4. `04_procurement_method_analytics.sql` (Q4.1–Q4.3)
- **Business Question**: How are procurement methods and notice types distributed, and how do submission deadlines vary by notice type?
- **SQL Concepts**: `PERCENTILE_CONT(0.5) WITHIN GROUP`, `FILTER (WHERE deadline_date >= publication_date)`, `CASE WHEN` cross-tabulation.
- **Observed Results**: `Request for Bids` (`619`, `30.95%`), `Request for Quotations` (`608`, `30.40%`), `Direct Selection` (`304`, `15.20%`, 100% `Contract Award`), `Consultant Qualification  Selection` (`196`, `9.80%`). Valid deadlines: `Contract Award` median `0.0` days; `Invitation for Bids` mean `21.03` / median `20.0` / max `83` days; `Request for Expression of Interest` mean `17.52` / median `16.0` / max `53` days.
- **Limitations**: `1` negative-duration REOI record (`-2` days) is excluded from valid duration stats via `FILTER`.

## 5. `05_regional_analytics.sql` (Q5.1–Q5.3)
- **Business Question**: How does procurement volume vary across World Bank regions, and what is the leading country and method mix in each?
- **SQL Concepts**: CTE + `ROW_NUMBER() OVER (PARTITION BY region ...)`, `regexp_replace` whitespace normalization, `CASE WHEN` pivots.
- **Observed Results**: `Western And Central Africa` (`472`, `23.60%`), `Eastern And Southern Africa` (`433`, `21.65%`), `Europe And Central Asia` (`242`, `12.10%`), `South Asia` (`227`, `11.35%`).

## 6. `06_window_function_analytics.sql` (Q6.1–Q6.3)
- **Business Question**: How do countries rank within regions, how does daily publication volume evolve, and which countries exceed the global average?
- **SQL Concepts**: `ROW_NUMBER()`, `RANK()`, `DENSE_RANK()`, `LAG()`, `SUM(...) OVER (ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`, multi-table `JOIN` + scalar subquery.
- **Observed Results**: Daily volume ranges from `12` (`2026-11-30`) to `159` (`2026-12-01`) with a running total reaching `2,000` on `2026-12-16`. Global average across specified countries is `15.10` notices/country.

## 7. `07_trend_analysis.sql` (Q7.1–Q7.4)
- **Business Question**: What are the monthly, yearly, country-level, and sector-level publication patterns?
- **SQL Concepts**: `DATE_TRUNC('month', ...)`, `TO_CHAR`, multi-CTE filtering.
- **Observed Results**: `2026-11` has `12` notices (`2026-11-30` only); `2026-12` has `1,988` notices (`2026-12-01` to `2026-12-16`). All `2,000` notices fall in calendar year `2026` / fiscal year `2027`.
- **Limitations**: 17-day window cannot support multi-year seasonality claims.

## 8. `08_advanced_insights.sql` (Q8.1–Q8.3)
- **Business Question**: How do deadline buckets, project concentration, and within-region notice-type shares behave?
- **SQL Concepts**: `CASE WHEN` bucketing, `SUM() OVER (PARTITION BY region)`.
- **Observed Results**: `Same-Day (0 days)` = `1,582` (`79.10%`), `Standard Window (15-30 days)` = `161` (`8.05%`), `Short Window (1-14 days)` = `133` (`6.65%`), `Extended Window (>30 days)` = `123` (`6.15%`), `Negative / Anomaly (<0 days)` = `1` (`0.05%`). Top project: `P513815` (`135` notices in India).
