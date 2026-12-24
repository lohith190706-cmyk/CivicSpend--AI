# CivicSpend AI V4.0 — SQL Analytics Architecture & Guide

## Overview
Phase 1 of **CivicSpend AI V4.0 (Advanced SQL Analytics)** establishes a modular, reproducible PostgreSQL analytics suite over the `2,000` authentic World Bank Procurement Notices (`DS00979`) records stored in `procurement_staging`, `dataset_metadata`, and `ingestion_runs`.

## SQL Module Structure

```text
sql/v4_analytics/
├── 01_database_exploration.sql       # Dataset overview, missingness, ingestion audit (Q1.1–Q1.3)
├── 02_country_analytics.sql          # Country counts, Top 10, method & notice-type pivots (Q2.1–Q2.4)
├── 03_sector_analytics.sql           # Primary sector counts, Top 10, country-sector matrix (Q3.1–Q3.4)
├── 04_procurement_method_analytics.sql # Methods, notice types, deadline stats, pivots (Q4.1–Q4.3)
├── 05_regional_analytics.sql         # Regional volume, top country/region, method pivot (Q5.1–Q5.3)
├── 06_window_function_analytics.sql  # ROW_NUMBER, RANK, DENSE_RANK, LAG, running totals (Q6.1–Q6.3)
├── 07_trend_analysis.sql             # Monthly, yearly, country & sector trends (Q7.1–Q7.4)
└── 08_advanced_insights.sql          # Duration buckets, top projects, regional share (Q8.1–Q8.3)
```

## Design Principles
1. **No Duplicate Counting**: All multi-table `JOIN`s (`procurement_staging` -> `dataset_metadata`, `ingestion_runs`) join strictly on 1:1 foreign keys (`dataset_id`, `ingestion_run_id`).
2. **Explicit NULL & Whitespace Handling**: Nullable strings (`country_name`, `region`, `sector`, `procurement_method`) are normalized with `COALESCE(NULLIF(TRIM(...), ''), 'Unspecified')` and `regexp_replace` where raw source strings contain extra whitespace.
3. **No Fabricated Monetary Metrics**: `DS00979` contains procurement notices only; all aggregations measure notice volume, project counts, and publication-to-deadline durations.
