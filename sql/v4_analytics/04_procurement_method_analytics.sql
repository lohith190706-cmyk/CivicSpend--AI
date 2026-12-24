-- =============================================================================
-- CivicSpend AI V4.0 - 04: Procurement Method & Notice-Type Analytics
-- =============================================================================

-- Q4.1: Procurement method distribution
SELECT
    COALESCE(NULLIF(TRIM(procurement_method), ''), 'Unspecified') AS procurement_method,
    COUNT(*) AS notice_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total
FROM procurement_staging
GROUP BY COALESCE(NULLIF(TRIM(procurement_method), ''), 'Unspecified')
ORDER BY notice_count DESC, procurement_method ASC;

-- Q4.2: Notice-type distribution with valid deadline duration statistics
SELECT
    COALESCE(NULLIF(TRIM(notice_type), ''), 'Unspecified') AS notice_type,
    COUNT(*) AS notice_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total,
    ROUND(AVG(deadline_date - publication_date) FILTER (WHERE deadline_date >= publication_date), 2) AS avg_valid_deadline_days,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY (deadline_date - publication_date))
        FILTER (WHERE deadline_date >= publication_date) AS median_valid_deadline_days,
    MAX(deadline_date - publication_date) FILTER (WHERE deadline_date >= publication_date) AS max_valid_deadline_days
FROM procurement_staging
GROUP BY COALESCE(NULLIF(TRIM(notice_type), ''), 'Unspecified')
ORDER BY notice_count DESC;

-- Q4.3: Procurement method vs. notice-type comparison (CASE WHEN pivot)
SELECT
    COALESCE(NULLIF(TRIM(procurement_method), ''), 'Unspecified') AS procurement_method,
    COUNT(*) AS total_notices,
    SUM(CASE WHEN notice_type = 'Contract Award' THEN 1 ELSE 0 END) AS contract_award,
    SUM(CASE WHEN notice_type = 'Invitation for Bids' THEN 1 ELSE 0 END) AS invitation_for_bids,
    SUM(CASE WHEN notice_type = 'Request for Expression of Interest' THEN 1 ELSE 0 END) AS request_for_eoi,
    SUM(CASE WHEN notice_type NOT IN ('Contract Award', 'Invitation for Bids', 'Request for Expression of Interest') THEN 1 ELSE 0 END) AS other_notices
FROM procurement_staging
GROUP BY COALESCE(NULLIF(TRIM(procurement_method), ''), 'Unspecified')
ORDER BY total_notices DESC;
