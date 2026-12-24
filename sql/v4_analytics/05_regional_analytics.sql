-- =============================================================================
-- CivicSpend AI V4.0 - 05: Regional Analytics
-- =============================================================================

-- Q5.1: Region-wise notice count and unique projects
SELECT
    COALESCE(NULLIF(TRIM(region), ''), 'Unspecified') AS region,
    COUNT(*) AS notice_count,
    COUNT(DISTINCT project_id) AS unique_projects,
    COUNT(DISTINCT country_name) FILTER (WHERE country_name IS NOT NULL) AS distinct_countries,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total
FROM procurement_staging
GROUP BY COALESCE(NULLIF(TRIM(region), ''), 'Unspecified')
ORDER BY notice_count DESC;

-- Q5.2: Top country within each World Bank region
WITH country_region_counts AS (
    SELECT
        COALESCE(NULLIF(TRIM(region), ''), 'Unspecified') AS region,
        COALESCE(NULLIF(TRIM(country_name), ''), 'Unspecified') AS country_name,
        COUNT(*) AS notice_count
    FROM procurement_staging
    GROUP BY
        COALESCE(NULLIF(TRIM(region), ''), 'Unspecified'),
        COALESCE(NULLIF(TRIM(country_name), ''), 'Unspecified')
),
ranked AS (
    SELECT
        region,
        country_name,
        notice_count,
        ROW_NUMBER() OVER (PARTITION BY region ORDER BY notice_count DESC, country_name ASC) AS rn
    FROM country_region_counts
)
SELECT
    region,
    country_name AS top_country_in_region,
    notice_count
FROM ranked
WHERE rn = 1
ORDER BY notice_count DESC;

-- Q5.3: Regional procurement method comparison (top 4 methods pivoted)
SELECT
    COALESCE(NULLIF(TRIM(region), ''), 'Unspecified') AS region,
    COUNT(*) AS total_notices,
    SUM(CASE WHEN procurement_method = 'Request for Bids' THEN 1 ELSE 0 END) AS request_for_bids,
    SUM(CASE WHEN procurement_method = 'Request for Quotations' THEN 1 ELSE 0 END) AS request_for_quotations,
    SUM(CASE WHEN procurement_method = 'Direct Selection' THEN 1 ELSE 0 END) AS direct_selection,
    SUM(CASE WHEN regexp_replace(TRIM(procurement_method), '\s+', ' ', 'g') = 'Consultant Qualification Selection' THEN 1 ELSE 0 END) AS consultant_qualification
FROM procurement_staging
GROUP BY COALESCE(NULLIF(TRIM(region), ''), 'Unspecified')
ORDER BY total_notices DESC;
