-- =============================================================================
-- CivicSpend AI V4.0 - 01: Database Exploration & Schema Audit
-- =============================================================================

-- Q1.1: Overall staging dataset overview with dataset_metadata provenance
SELECT
    dm.dataset_key,
    dm.source_name,
    COUNT(ps.id) AS total_notices,
    COUNT(DISTINCT ps.project_id) AS unique_projects,
    COUNT(DISTINCT ps.country_name) FILTER (WHERE ps.country_name IS NOT NULL) AS unique_countries,
    COUNT(DISTINCT ps.region) FILTER (WHERE ps.region IS NOT NULL) AS unique_regions,
    COUNT(DISTINCT NULLIF(TRIM(split_part(ps.sector, ';', 1)), '')) AS unique_primary_sectors,
    COUNT(DISTINCT ps.notice_type) FILTER (WHERE ps.notice_type IS NOT NULL) AS notice_types_count,
    COUNT(DISTINCT ps.procurement_method) FILTER (WHERE ps.procurement_method IS NOT NULL) AS procurement_methods_count,
    MIN(ps.publication_date) AS min_publication_date,
    MAX(ps.publication_date) AS max_publication_date
FROM procurement_staging ps
JOIN dataset_metadata dm
    ON ps.dataset_id = dm.id
GROUP BY dm.dataset_key, dm.source_name;

-- Q1.2: Missing-value analysis across key procurement_staging columns
SELECT
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (WHERE country_code IS NULL OR TRIM(country_code) = '') AS missing_country_code,
    ROUND(100.0 * COUNT(*) FILTER (WHERE country_code IS NULL OR TRIM(country_code) = '') / COUNT(*), 2) AS missing_country_code_pct,
    COUNT(*) FILTER (WHERE country_name IS NULL OR TRIM(country_name) = '') AS missing_country_name,
    ROUND(100.0 * COUNT(*) FILTER (WHERE country_name IS NULL OR TRIM(country_name) = '') / COUNT(*), 2) AS missing_country_name_pct,
    COUNT(*) FILTER (WHERE region IS NULL OR TRIM(region) = '') AS missing_region,
    ROUND(100.0 * COUNT(*) FILTER (WHERE region IS NULL OR TRIM(region) = '') / COUNT(*), 2) AS missing_region_pct,
    COUNT(*) FILTER (WHERE sector IS NULL OR TRIM(sector) = '') AS missing_sector,
    ROUND(100.0 * COUNT(*) FILTER (WHERE sector IS NULL OR TRIM(sector) = '') / COUNT(*), 2) AS missing_sector_pct,
    COUNT(*) FILTER (WHERE bid_description IS NULL OR TRIM(bid_description) = '') AS missing_bid_description,
    COUNT(*) FILTER (WHERE procurement_category IS NULL OR TRIM(procurement_category) = '') AS missing_procurement_category,
    COUNT(*) FILTER (WHERE procurement_method IS NULL OR TRIM(procurement_method) = '') AS missing_procurement_method,
    COUNT(*) FILTER (WHERE deadline_date IS NULL) AS missing_deadline_date
FROM procurement_staging;

-- Q1.3: Ingestion run audit history joined with dataset_metadata
SELECT
    ir.id AS run_id,
    dm.dataset_key,
    ir.status,
    ir.total_examined,
    ir.valid_records,
    ir.rejected_records,
    ir.inserted_records,
    ir.skipped_duplicates,
    ir.started_at,
    ir.completed_at
FROM ingestion_runs ir
JOIN dataset_metadata dm
    ON ir.dataset_id = dm.id
ORDER BY ir.id;
