-- =============================================================================
-- CivicSpend AI V4.0 - 02: Country Analytics
-- =============================================================================

-- Q2.1: Country-wise notice count (including Unspecified) with share percentage
SELECT
    COALESCE(NULLIF(TRIM(country_name), ''), 'Unspecified') AS country_name,
    COUNT(*) AS notice_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total
FROM procurement_staging
GROUP BY COALESCE(NULLIF(TRIM(country_name), ''), 'Unspecified')
ORDER BY notice_count DESC, country_name ASC;

-- Q2.2: Top 10 specified countries by notice volume
SELECT
    country_name,
    COUNT(*) AS notice_count,
    COUNT(DISTINCT project_id) AS unique_projects,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM procurement_staging), 2) AS pct_of_all_notices
FROM procurement_staging
WHERE country_name IS NOT NULL AND TRIM(country_name) <> ''
GROUP BY country_name
ORDER BY notice_count DESC, country_name ASC
LIMIT 10;

-- Q2.3: Procurement method distribution for the Top 10 specified countries
WITH top_countries AS (
    SELECT country_name
    FROM procurement_staging
    WHERE country_name IS NOT NULL AND TRIM(country_name) <> ''
    GROUP BY country_name
    ORDER BY COUNT(*) DESC, country_name ASC
    LIMIT 10
)
SELECT
    ps.country_name,
    COALESCE(NULLIF(TRIM(ps.procurement_method), ''), 'Unspecified') AS procurement_method,
    COUNT(*) AS notice_count
FROM procurement_staging ps
JOIN top_countries tc
    ON ps.country_name = tc.country_name
GROUP BY ps.country_name, COALESCE(NULLIF(TRIM(ps.procurement_method), ''), 'Unspecified')
ORDER BY ps.country_name ASC, notice_count DESC;

-- Q2.4: Notice-type distribution across the Top 10 specified countries (CASE WHEN pivot)
WITH top_countries AS (
    SELECT country_name
    FROM procurement_staging
    WHERE country_name IS NOT NULL AND TRIM(country_name) <> ''
    GROUP BY country_name
    ORDER BY COUNT(*) DESC, country_name ASC
    LIMIT 10
)
SELECT
    ps.country_name,
    COUNT(*) AS total_notices,
    SUM(CASE WHEN ps.notice_type = 'Contract Award' THEN 1 ELSE 0 END) AS contract_award,
    SUM(CASE WHEN ps.notice_type = 'Invitation for Bids' THEN 1 ELSE 0 END) AS invitation_for_bids,
    SUM(CASE WHEN ps.notice_type = 'Request for Expression of Interest' THEN 1 ELSE 0 END) AS request_for_eoi,
    SUM(CASE WHEN ps.notice_type NOT IN ('Contract Award', 'Invitation for Bids', 'Request for Expression of Interest') THEN 1 ELSE 0 END) AS other_notices
FROM procurement_staging ps
JOIN top_countries tc
    ON ps.country_name = tc.country_name
GROUP BY ps.country_name
ORDER BY total_notices DESC, ps.country_name ASC;
