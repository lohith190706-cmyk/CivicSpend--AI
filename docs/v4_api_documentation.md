# CivicSpend AI V4.0 — SQL Analytics API Documentation

All endpoints under `/api/v1/analytics/sql/*` query PostgreSQL analytical views directly (`data_source: "postgresql_views"`) and return `HTTP 503` if PostgreSQL is unreachable (no silent CSV fallback).

## Endpoints & Supported Parameterized Filters

| Endpoint | Filters | Description |
| :--- | :--- | :--- |
| `GET /api/v1/analytics/sql/overview` | `country`, `region`, `sector`, `procurement_method`, `notice_type`, `publication_year` | Aggregate counts, date range, and deadline metrics from `vw_procurement_cleaned`. |
| `GET /api/v1/analytics/sql/countries` | `limit` (1–200), `include_unspecified`, `region`, `notice_type`, `publication_year` | Ranked country breakdown from `vw_country_summary` or filtered `vw_procurement_cleaned`. |
| `GET /api/v1/analytics/sql/sectors` | `limit` (1–100), `include_unspecified`, `country`, `region`, `procurement_method`, `publication_year` | Ranked primary sector breakdown from `vw_sector_summary`. |
| `GET /api/v1/analytics/sql/regions` | `notice_type`, `procurement_method`, `publication_year` | Regional breakdown from `vw_region_summary`. |
| `GET /api/v1/analytics/sql/methods` | `country`, `region`, `sector`, `notice_type`, `publication_year` | Procurement method and notice-type distributions from `vw_procurement_method_summary` & `vw_notice_type_summary`. |
| `GET /api/v1/analytics/sql/trends` | `country`, `region`, `sector`, `publication_year` | Monthly publication counts and running totals from `vw_monthly_trends`. |
| `GET /api/v1/analytics/sql/projects` | `limit` (1–200), `country`, `region`, `sector`, `publication_year` | Top ranked World Bank projects from `vw_project_rankings`. |

## Actual Response Examples (PostgreSQL 17.12)

`GET /api/v1/analytics/sql/overview`:
```json
{
  "data_source": "postgresql_views",
  "filters": {"country": null, "region": null, "sector": null, "procurement_method": null, "notice_type": null, "publication_year": null},
  "total_notices": 2000,
  "unique_projects": 564,
  "unique_countries": 118,
  "unique_regions": 7,
  "unique_primary_sectors": 52,
  "notice_types_count": 5,
  "procurement_methods_count": 9,
  "min_publication_date": "2026-11-30",
  "max_publication_date": "2026-12-16",
  "avg_valid_deadline_days": 4.9,
  "negative_deadline_count": 1
}
```
