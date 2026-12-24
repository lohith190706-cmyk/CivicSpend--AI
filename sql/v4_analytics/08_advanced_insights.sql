-- =============================================================================
-- CivicSpend AI V4.0 - 08: Advanced Insights & Data Quality Checks
-- =============================================================================

-- Q8.1: Publication-to-deadline duration bucketing (CASE WHEN)
SELECT
    CASE
        WHEN deadline_date IS NULL OR publication_date IS NULL THEN 'Missing Date'
        WHEN (deadline_date - publication_date) < 0 THEN 'Negative / Anomaly (<0 days)'
        WHEN (deadline_date - publication_date) = 0 THEN 'Same-Day (0 days)'
        WHEN (deadline_date - publication_date) BETWEEN 1 AND 14 THEN 'Short Window (1-14 days)'
        WHEN (deadline_date - publication_date) BETWEEN 15 AND 30 THEN 'Standard Window (15-30 days)'
        ELSE 'Extended Window (>30 days)'
    END AS duration_bucket,
    COUNT(*) AS notice_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total
FROM procurement_staging
GROUP BY
    CASE
        WHEN deadline_date IS NULL OR publication_date IS NULL THEN 'Missing Date'
        WHEN (deadline_date - publication_date) < 0 THEN 'Negative / Anomaly (<0 days)'
        WHEN (deadline_date - publication_date) = 0 THEN 'Same-Day (0 days)'
        WHEN (deadline_date - publication_date) BETWEEN 1 AND 14 THEN 'Short Window (1-14 days)'
        WHEN (deadline_date - publication_date) BETWEEN 15 AND 30 THEN 'Standard Window (15-30 days)'
        ELSE 'Extended Window (>30 days)'
    END
ORDER BY notice_count DESC;

-- Q8.2: Top 10 most active World Bank projects by notice count
SELECT
    project_id,
    MAX(project_name) AS project_name,
    COALESCE(MAX(country_name), 'Unspecified') AS country_name,
    COUNT(*) AS notice_count,
    COUNT(DISTINCT notice_type) AS distinct_notice_types
FROM procurement_staging
WHERE project_id IS NOT NULL
GROUP BY project_id
ORDER BY notice_count DESC, project_id ASC
LIMIT 10;

-- Q8.3: Regional notice-type share using window partition totals
WITH region_notice AS (
    SELECT
        COALESCE(NULLIF(TRIM(region), ''), 'Unspecified') AS region,
        notice_type,
        COUNT(*) AS notice_count
    FROM procurement_staging
    GROUP BY COALESCE(NULLIF(TRIM(region), ''), 'Unspecified'), notice_type
)
SELECT
    region,
    notice_type,
    notice_count,
    SUM(notice_count) OVER (PARTITION BY region) AS region_total,
    ROUND(100.0 * notice_count / SUM(notice_count) OVER (PARTITION BY region), 2) AS share_within_region_pct
FROM region_notice
ORDER BY region_total DESC, region ASC, notice_count DESC;
