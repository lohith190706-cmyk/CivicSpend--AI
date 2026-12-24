# CivicSpend AI V4.0 — Analytical Findings (PostgreSQL SQL Suite)

All findings below are derived directly from executing `sql/v4_analytics/*.sql` against `procurement_staging` (`2,000` records, `2026-11-30` to `2026-12-16`).

1. **Exact V3.0–V4.0 Reconciliation**: PostgreSQL SQL queries reproduce V3.0 metrics identically (`2,000` notices, `564` projects, `118` specified countries, `7` specified regions, `52` primary sectors).
2. **Project Concentration**: A single project—`P513815` (*Resilient Action for Development and Disaster Recovery Himachal Pradesh*, India)—accounts for **135** notices (`6.75%` of the entire 2,000-record feed), explaining why India ranks #1 (`128` notices with `country_name = 'India'`).
3. **Method-Stage Coupling**: `Direct Selection` (`304` notices) is **100%** `Contract Award`, whereas `Request for Bids` (`619`) splits `426` `Contract Award` / `192` `Invitation for Bids` / `1` `Invitation for Prequalification`.
4. **Deadline Window Stratification**: `79.10%` (`1,582`) of notices are same-day (`0` days), while active competitive notices (`IFB` median `20.0` days, `REOI` median `16.0` days) account for nearly all positive submission windows (`417` notices). Only `1` record (`0.05%`) has a negative deadline (`<0` days).
5. **Raw Whitespace & Label Mixing**: PostgreSQL queries revealed `"Consultant Qualification  Selection"` (double space) in raw `procurement_method` and regional aggregates stored in `country_name`, reinforcing the value of normalized views/layers in V4.0 Phase 2.
