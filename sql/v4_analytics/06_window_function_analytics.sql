-- =============================================================================
-- CivicSpend AI V4.0 - 06: Window Functions, CTEs, Subqueries & Multi-JOINs
-- =============================================================================

-- Q6.1: Country ranking within each region using ROW_NUMBER, RANK, and DENSE_RANK
WITH regional_country_counts AS (
    SELECT
        COALESCE(NULLIF(TRIM(region), ''), 'Unspecified') AS region,
        country_name,
        COUNT(*) AS notice_count
    FROM procurement_staging
    WHERE country_name IS NOT NULL AND TRIM(country_name) <> ''
    GROUP BY COALESCE(NULLIF(TRIM(region), ''), 'Unspecified'), country_name
)
SELECT
    region,
    country_name,
    notice_count,
    ROW_NUMBER() OVER (PARTITION BY region ORDER BY notice_count DESC, country_name ASC) AS row_num,
    RANK() OVER (PARTITION BY region ORDER BY notice_count DESC) AS rank_pos,
    DENSE_RANK() OVER (PARTITION BY region ORDER BY notice_count DESC) AS dense_rank_pos
FROM regional_country_counts
ORDER BY region ASC, row_num ASC;

-- Q6.2: Daily publication volume with LAG() day-over-day change and running total
WITH daily_counts AS (
    SELECT
        publication_date,
        COUNT(*) AS daily_notices
    FROM procurement_staging
    WHERE publication_date IS NOT NULL
    GROUP BY publication_date
)
SELECT
    publication_date,
    daily_notices,
    LAG(daily_notices) OVER (ORDER BY publication_date) AS prev_day_notices,
    daily_notices - COALESCE(LAG(daily_notices) OVER (ORDER BY publication_date), daily_notices) AS day_over_day_delta,
    SUM(daily_notices) OVER (ORDER BY publication_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total_notices
FROM daily_counts
ORDER BY publication_date ASC;

-- Q6.3: Multi-table JOIN + Subquery comparing country volume vs. global average
WITH country_totals AS (
    SELECT
        ps.country_name,
        dm.dataset_key,
        ir.run_uuid,
        COUNT(*) AS notice_count
    FROM procurement_staging ps
    JOIN dataset_metadata dm
        ON ps.dataset_id = dm.id
    JOIN ingestion_runs ir
        ON ps.ingestion_run_id = ir.id
    WHERE ps.country_name IS NOT NULL AND TRIM(ps.country_name) <> ''
    GROUP BY ps.country_name, dm.dataset_key, ir.run_uuid
)
SELECT
    country_name,
    dataset_key,
    notice_count,
    ROUND((SELECT AVG(notice_count) FROM country_totals), 2) AS avg_notices_per_country,
    CASE
        WHEN notice_count >= (SELECT AVG(notice_count) FROM country_totals) THEN 'Above Average'
        ELSE 'Below Average'
    END AS volume_tier
FROM country_totals
ORDER BY notice_count DESC, country_name ASC
LIMIT 15;
