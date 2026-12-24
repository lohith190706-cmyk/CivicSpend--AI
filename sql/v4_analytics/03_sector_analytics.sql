-- =============================================================================
-- CivicSpend AI V4.0 - 03: Sector Analytics
-- =============================================================================

-- Q3.1: Primary sector-wise notice count (including Unspecified)
SELECT
    COALESCE(NULLIF(TRIM(split_part(sector, ';', 1)), ''), 'Unspecified') AS primary_sector,
    COUNT(*) AS notice_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total
FROM procurement_staging
GROUP BY COALESCE(NULLIF(TRIM(split_part(sector, ';', 1)), ''), 'Unspecified')
ORDER BY notice_count DESC, primary_sector ASC;

-- Q3.2: Top 10 specified primary sectors
SELECT
    TRIM(split_part(sector, ';', 1)) AS primary_sector,
    COUNT(*) AS notice_count,
    COUNT(DISTINCT project_id) AS unique_projects
FROM procurement_staging
WHERE sector IS NOT NULL AND TRIM(sector) <> ''
GROUP BY TRIM(split_part(sector, ';', 1))
ORDER BY notice_count DESC, primary_sector ASC
LIMIT 10;

-- Q3.3: Country-sector comparison (Top 5 specified countries x Top 5 specified primary sectors)
WITH top_countries AS (
    SELECT country_name
    FROM procurement_staging
    WHERE country_name IS NOT NULL AND TRIM(country_name) <> ''
    GROUP BY country_name
    ORDER BY COUNT(*) DESC
    LIMIT 5
),
top_sectors AS (
    SELECT TRIM(split_part(sector, ';', 1)) AS primary_sector
    FROM procurement_staging
    WHERE sector IS NOT NULL AND TRIM(sector) <> ''
    GROUP BY TRIM(split_part(sector, ';', 1))
    ORDER BY COUNT(*) DESC
    LIMIT 5
)
SELECT
    ps.country_name,
    TRIM(split_part(ps.sector, ';', 1)) AS primary_sector,
    COUNT(*) AS notice_count
FROM procurement_staging ps
JOIN top_countries tc
    ON ps.country_name = tc.country_name
JOIN top_sectors ts
    ON TRIM(split_part(ps.sector, ';', 1)) = ts.primary_sector
GROUP BY ps.country_name, TRIM(split_part(ps.sector, ';', 1))
ORDER BY ps.country_name ASC, notice_count DESC;

-- Q3.4: Procurement method distribution across Top 10 specified primary sectors
WITH top_sectors AS (
    SELECT TRIM(split_part(sector, ';', 1)) AS primary_sector
    FROM procurement_staging
    WHERE sector IS NOT NULL AND TRIM(sector) <> ''
    GROUP BY TRIM(split_part(sector, ';', 1))
    ORDER BY COUNT(*) DESC
    LIMIT 10
)
SELECT
    TRIM(split_part(ps.sector, ';', 1)) AS primary_sector,
    COALESCE(NULLIF(TRIM(ps.procurement_method), ''), 'Unspecified') AS procurement_method,
    COUNT(*) AS notice_count
FROM procurement_staging ps
JOIN top_sectors ts
    ON TRIM(split_part(ps.sector, ';', 1)) = ts.primary_sector
GROUP BY TRIM(split_part(ps.sector, ';', 1)), COALESCE(NULLIF(TRIM(ps.procurement_method), ''), 'Unspecified')
ORDER BY primary_sector ASC, notice_count DESC;
