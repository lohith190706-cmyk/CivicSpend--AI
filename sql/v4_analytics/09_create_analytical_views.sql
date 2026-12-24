-- =============================================================================
-- CivicSpend AI V4.0 Phase 2 - Reusable PostgreSQL Analytical Views
-- =============================================================================

CREATE OR REPLACE VIEW vw_procurement_cleaned AS
SELECT
    id,
    dataset_id,
    ingestion_run_id,
    source_record_id,
    project_id,
    COALESCE(NULLIF(regexp_replace(TRIM(project_name), '\s+', ' ', 'g'), ''), 'Unspecified') AS project_name_clean,
    COALESCE(NULLIF(UPPER(TRIM(country_code)), ''), 'UNSPECIFIED') AS country_code_clean,
    COALESCE(NULLIF(regexp_replace(TRIM(country_name), '\s+', ' ', 'g'), ''), 'Unspecified') AS country_name_clean,
    COALESCE(NULLIF(regexp_replace(TRIM(region), '\s+', ' ', 'g'), ''), 'Unspecified') AS region_clean,
    COALESCE(NULLIF(regexp_replace(TRIM(split_part(sector, ';', 1)), '\s+', ' ', 'g'), ''), 'Unspecified') AS primary_sector,
    COALESCE(NULLIF(regexp_replace(TRIM(notice_type), '\s+', ' ', 'g'), ''), 'Unspecified') AS notice_type_clean,
    COALESCE(NULLIF(regexp_replace(TRIM(procurement_category), '\s+', ' ', 'g'), ''), 'Unspecified') AS procurement_category_clean,
    COALESCE(NULLIF(regexp_replace(TRIM(procurement_method), '\s+', ' ', 'g'), ''), 'Unspecified') AS procurement_method_clean,
    publication_date,
    deadline_date,
    (deadline_date - publication_date) AS deadline_duration_days,
    CASE
        WHEN deadline_date IS NULL OR publication_date IS NULL THEN 'Missing Date'
        WHEN (deadline_date - publication_date) < 0 THEN 'Negative / Anomaly (<0 days)'
        WHEN (deadline_date - publication_date) = 0 THEN 'Same-Day (0 days)'
        WHEN (deadline_date - publication_date) BETWEEN 1 AND 14 THEN 'Short Window (1-14 days)'
        WHEN (deadline_date - publication_date) BETWEEN 15 AND 30 THEN 'Standard Window (15-30 days)'
        ELSE 'Extended Window (>30 days)'
    END AS duration_bucket,
    TO_CHAR(DATE_TRUNC('month', publication_date), 'YYYY-MM') AS publication_month,
    publication_fiscal_year,
    publication_calendar_year,
    source_url
FROM procurement_staging;

CREATE OR REPLACE VIEW vw_country_summary AS
SELECT
    country_name_clean,
    COUNT(*) AS notice_count,
    COUNT(DISTINCT project_id) AS unique_projects,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total,
    DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS country_rank
FROM vw_procurement_cleaned
GROUP BY country_name_clean;

CREATE OR REPLACE VIEW vw_sector_summary AS
SELECT
    primary_sector,
    COUNT(*) AS notice_count,
    COUNT(DISTINCT project_id) AS unique_projects,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total,
    DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS sector_rank
FROM vw_procurement_cleaned
GROUP BY primary_sector;

CREATE OR REPLACE VIEW vw_region_summary AS
SELECT
    region_clean,
    COUNT(*) AS notice_count,
    COUNT(DISTINCT project_id) AS unique_projects,
    COUNT(DISTINCT country_name_clean) FILTER (WHERE country_name_clean <> 'Unspecified') AS distinct_countries,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total,
    DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS region_rank
FROM vw_procurement_cleaned
GROUP BY region_clean;

CREATE OR REPLACE VIEW vw_procurement_method_summary AS
SELECT
    procurement_method_clean,
    COUNT(*) AS notice_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total,
    SUM(CASE WHEN notice_type_clean = 'Contract Award' THEN 1 ELSE 0 END) AS contract_award_count,
    SUM(CASE WHEN notice_type_clean = 'Invitation for Bids' THEN 1 ELSE 0 END) AS ifb_count,
    SUM(CASE WHEN notice_type_clean = 'Request for Expression of Interest' THEN 1 ELSE 0 END) AS reoi_count
FROM vw_procurement_cleaned
GROUP BY procurement_method_clean;

CREATE OR REPLACE VIEW vw_notice_type_summary AS
SELECT
    notice_type_clean,
    COUNT(*) AS notice_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total,
    ROUND(AVG(deadline_duration_days) FILTER (WHERE deadline_duration_days >= 0), 2) AS avg_valid_deadline_days,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY deadline_duration_days)
        FILTER (WHERE deadline_duration_days >= 0) AS median_valid_deadline_days,
    MAX(deadline_duration_days) FILTER (WHERE deadline_duration_days >= 0) AS max_valid_deadline_days
FROM vw_procurement_cleaned
GROUP BY notice_type_clean;

CREATE OR REPLACE VIEW vw_monthly_trends AS
SELECT
    publication_month,
    publication_calendar_year,
    COUNT(*) AS notice_count,
    COUNT(DISTINCT project_id) AS unique_projects,
    SUM(COUNT(*)) OVER (ORDER BY publication_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total_notices
FROM vw_procurement_cleaned
WHERE publication_month IS NOT NULL
GROUP BY publication_month, publication_calendar_year;

CREATE OR REPLACE VIEW vw_project_rankings AS
SELECT
    project_id,
    MAX(project_name_clean) AS project_name,
    MAX(country_name_clean) AS country_name_clean,
    MAX(region_clean) AS region_clean,
    MAX(primary_sector) AS primary_sector,
    COUNT(*) AS notice_count,
    COUNT(DISTINCT notice_type_clean) AS distinct_notice_types,
    DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS project_rank
FROM vw_procurement_cleaned
WHERE project_id IS NOT NULL
GROUP BY project_id;
