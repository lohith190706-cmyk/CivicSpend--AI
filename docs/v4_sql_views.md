# CivicSpend AI V4.0 — PostgreSQL Analytical Views (`docs/v4_sql_views.md`)

Defined in `sql/v4_analytics/09_create_analytical_views.sql` and managed via Alembic migration `0002_v4_analytical_views`.

| View Name | Row Count | Purpose & Logic |
| :--- | :--- | :--- |
| `vw_procurement_cleaned` | `2,000` | Base virtual view normalizing whitespace (`regexp_replace`), `NULL`s (`COALESCE`), primary sector (`split_part`), deadline durations, duration buckets, and publication month. |
| `vw_country_summary` | `119` | Country-level notice count, unique projects, `%` share, and `DENSE_RANK()`. |
| `vw_sector_summary` | `53` | Primary sector notice count, unique projects, `%` share, and `DENSE_RANK()`. |
| `vw_region_summary` | `8` | World Bank region notice count, unique projects, distinct countries, `%` share, and `DENSE_RANK()`. |
| `vw_procurement_method_summary` | `10` | Method counts pivoted across `Contract Award`, `Invitation for Bids`, and `Request for Expression of Interest`. |
| `vw_notice_type_summary` | `5` | Notice-type counts with `AVG`, `PERCENTILE_CONT(0.5)` median, and `MAX` valid deadline days (`>= 0`). |
| `vw_monthly_trends` | `2` | Monthly notice volume, unique projects, and cumulative `SUM() OVER (...)` running total. |
| `vw_project_rankings` | `564` | Project-level notice volume, distinct notice types, and `DENSE_RANK()`. |

## Limitations
- Standard PostgreSQL views compute aggregates dynamically on read; at 2,000 rows latency is ~480–720 ms per HTTP call, whereas larger future datasets may benefit from materialized views.
- `DS00979` contains procurement notices only (no monetary contract award amounts).
