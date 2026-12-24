# CivicSpend AI V4.0 — SQL Explorer Guide

## Purpose
The **SQL Explorer (Learning Mode)** tab in `frontend/pages/sql_analytics_dashboard.py` provides a safe, read-only reference of the analytical SQL queries powering CivicSpend AI.

## Security Boundary
- **No unrestricted SQL execution**: Users cannot submit arbitrary SQL strings to the database. Only curated queries defined in `frontend/utils/sql_explorer_catalog.py` are displayed.

## Covered SQL Concepts
1. **High-Volume Countries**: `GROUP BY`, `HAVING`, `COALESCE`, `ORDER BY`
2. **Country Volume vs. Global Average**: Multi-table `JOIN`, `CTE`, Scalar `Subquery`, `CASE WHEN`
3. **Intra-Regional Country Rankings**: `CTE`, `ROW_NUMBER()`, `RANK()`, `DENSE_RANK()`, `PARTITION BY`
4. **Daily Publication Velocity**: `CTE`, `LAG()`, `SUM() OVER (ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`
5. **Deadline Window Stratification**: `CASE WHEN` bucketing, `GROUP BY`, window percentage
