# V3.0 Key Analytical Findings & Limitations — CivicSpend AI

## Key Findings (World Bank DS00979, `2026-11-30` to `2026-12-16`, `n = 2,000`)

1. **High Concentration in Contract Award Notices**: `Contract Award` notices account for **74.4%** (`1,488 / 2,000`) of the recent feed, followed by `Invitation for Bids` (`260`, 13.0%) and `Request for Expression of Interest` (`247`, 12.35%).
2. **Regional Concentration**: Sub-Saharan Africa leads volume in this window (`Western and Central Africa`: `472`, `Eastern and Southern Africa`: `433`), together representing **45.25%** of all notices.
3. **Method-Category Alignment**: Procurement method selection is strongly associated with procurement category ($\chi^2 = 1823.58$, Cramér's $V = 0.5563$, $p < 10^{-16}$): `Request for Bids` (`619`) and `Request for Quotations` (`608`) dominate Goods/Works, while `Consultant Qualification Selection` (`196`), `QCBS` (`123`), and `Individual Consultant Selection` (`114`) serve Consultant Services.
4. **Zero-Inflated Deadline Durations & IQR Artifact**: All `1,488` `Contract Award` notices (plus `94` same-day notices) record `deadline_date == publication_date` (`0` days), making global `Q1 = Q3 = 0.0`. Consequently, a pooled IQR fence flags all `417` positive-duration notices (`231` REOI, `185` IFB, `1` Prequalification) even though their submission windows (`mean = 23.48`, `median = 21.0`, `Q1 = 14.0`, `Q3 = 33.0`, `max = 83.0` days) are normal operational timelines (Kruskal-Wallis $H = 1536.60$, $p < 10^{-16}$).
5. **Source-Level Missingness & Label Mixing**: `sector` is missing in `29.85%` of records, `country_code` in `24.85%`, and `country_name`/`region` in `10.90%`. Furthermore, `country_name` occasionally contains regional aggregates (e.g., `Western and Central Africa`: `123`).

## Data Limitations

- **No Monetary Values**: `DS00979` does not include contract award dollar amounts or currency fields; expenditure/spending totals cannot be computed from this dataset alone.
- **Short Temporal Window**: The 2,000-record sample spans 17 days (`2026-11-30` to `2026-12-16`), which is insufficient for multi-year seasonality claims.
- **1 Negative Deadline Anomaly**: 1 record has `deadline_date < publication_date` and is isolated in `data/processed/investigation_procurement_records.csv`.
