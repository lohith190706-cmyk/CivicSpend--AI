-- =============================================================================
-- CivicSpend AI V4.0 - 07: Trend Analysis
-- =============================================================================

-- Q7.1: Monthly publication trends
SELECT
    TO_CHAR(DATE_TRUNC('month', publication_date), 'YYYY-MM') AS publication_month,
    COUNT(*) AS notice_count,
    COUNT(DISTINCT project_id) AS unique_projects
FROM procurement_staging
WHERE publication_date IS NOT NULL
GROUP BY DATE_TRUNC('month', publication_date)
ORDER BY DATE_TRUNC('month', publication_date) ASC;

-- Q7.2: Calendar-year and World Bank fiscal-year publication summary
SELECT
    publication_calendar_year,
    publication_fiscal_year,
    COUNT(*) AS notice_count
FROM procurement_staging
GROUP BY publication_calendar_year, publication_fiscal_year
ORDER BY publication_calendar_year ASC, publication_fiscal_year ASC;

-- Q7.3: Daily publication trends for Top 5 specified countries
WITH top_5_countries AS (
    SELECT country_name
    FROM procurement_staging
    WHERE country_name IS NOT NULL AND TRIM(country_name) <> ''
    GROUP BY country_name
    ORDER BY COUNT(*) DESC
    LIMIT 5
)
SELECT
    ps.publication_date,
    ps.country_name,
    COUNT(*) AS notice_count
FROM procurement_staging ps
JOIN top_5_countries t5
    ON ps.country_name = t5.country_name
WHERE ps.publication_date IS NOT NULL
GROUP BY ps.publication_date, ps.country_name
ORDER BY ps.publication_date ASC, notice_count DESC;

-- Q7.4: Monthly publication trends for Top 5 specified primary sectors
WITH top_5_sectors AS (
    SELECT TRIM(split_part(sector, ';', 1)) AS primary_sector
    FROM procurement_staging
    WHERE sector IS NOT NULL AND TRIM(sector) <> ''
    GROUP BY TRIM(split_part(sector, ';', 1))
    ORDER BY COUNT(*) DESC
    LIMIT 5
)
SELECT
    TO_CHAR(DATE_TRUNC('month', ps.publication_date), 'YYYY-MM') AS publication_month,
    TRIM(split_part(ps.sector, ';', 1)) AS primary_sector,
    COUNT(*) AS notice_count
FROM procurement_staging ps
JOIN top_5_sectors t5
    ON TRIM(split_part(ps.sector, ';', 1)) = t5.primary_sector
WHERE ps.publication_date IS NOT NULL
GROUP BY DATE_TRUNC('month', ps.publication_date), TRIM(split_part(ps.sector, ';', 1))
ORDER BY DATE_TRUNC('month', ps.publication_date) ASC, notice_count DESC;
