"""Curated, read-only SQL Explorer catalog for CivicSpend AI V4.0 Phase 3.

Contains approved project SQL queries only; never executes arbitrary user SQL.
"""

from typing import TypedDict


class SqlExplorerEntry(TypedDict):
    id: str
    title: str
    concepts: list[str]
    business_question: str
    sql: str
    expected_structure: str
    business_interpretation: str


SQL_EXPLORER_CATALOG: list[SqlExplorerEntry] = [
    {
        "id": "q1_country_having",
        "title": "High-Volume Countries (GROUP BY + HAVING)",
        "concepts": ["GROUP BY", "HAVING", "COALESCE", "ORDER BY"],
        "business_question": "Which specified countries have published at least 30 procurement notices in the current dataset?",
        "sql": (
            "SELECT\n"
            "    COALESCE(NULLIF(TRIM(country_name), ''), 'Unspecified') AS country_name,\n"
            "    COUNT(*) AS notice_count,\n"
            "    COUNT(DISTINCT project_id) AS unique_projects\n"
            "FROM procurement_staging\n"
            "WHERE country_name IS NOT NULL\n"
            "GROUP BY COALESCE(NULLIF(TRIM(country_name), ''), 'Unspecified')\n"
            "HAVING COUNT(*) >= 30\n"
            "ORDER BY notice_count DESC;"
        ),
        "expected_structure": "Columns: country_name (text), notice_count (bigint), unique_projects (bigint) — filtered to groups with >= 30 notices.",
        "business_interpretation": "Separates high-activity procurement countries (e.g., India with 128 notices) from long-tail countries with only 1–5 notices.",
    },
    {
        "id": "q2_multi_join_subquery",
        "title": "Country Volume vs. Global Average (Multi-JOIN + Subquery)",
        "concepts": ["JOIN", "CTE", "Subquery", "CASE WHEN"],
        "business_question": "How does each country's notice volume compare against the global average across all specified countries?",
        "sql": (
            "WITH country_totals AS (\n"
            "    SELECT ps.country_name, dm.dataset_key, COUNT(*) AS notice_count\n"
            "    FROM procurement_staging ps\n"
            "    JOIN dataset_metadata dm ON ps.dataset_id = dm.id\n"
            "    JOIN ingestion_runs ir ON ps.ingestion_run_id = ir.id\n"
            "    WHERE ps.country_name IS NOT NULL\n"
            "    GROUP BY ps.country_name, dm.dataset_key\n"
            ")\n"
            "SELECT\n"
            "    country_name,\n"
            "    notice_count,\n"
            "    ROUND((SELECT AVG(notice_count) FROM country_totals), 2) AS avg_notices_per_country,\n"
            "    CASE\n"
            "        WHEN notice_count >= (SELECT AVG(notice_count) FROM country_totals) THEN 'Above Average'\n"
            "        ELSE 'Below Average'\n"
            "    END AS volume_tier\n"
            "FROM country_totals\n"
            "ORDER BY notice_count DESC;"
        ),
        "expected_structure": "Columns: country_name, notice_count, avg_notices_per_country (numeric), volume_tier ('Above Average' | 'Below Average').",
        "business_interpretation": "Shows which countries exceed the 15.10-notice global average per country while preserving provenance via 1:1 foreign-key JOINs.",
    },
    {
        "id": "q3_window_rankings",
        "title": "Intra-Regional Country Rankings (ROW_NUMBER, RANK, DENSE_RANK)",
        "concepts": ["CTE", "ROW_NUMBER", "RANK", "DENSE_RANK", "PARTITION BY"],
        "business_question": "How do countries rank within each World Bank region, and how do the three ranking functions handle ties?",
        "sql": (
            "WITH regional_country_counts AS (\n"
            "    SELECT\n"
            "        COALESCE(NULLIF(TRIM(region), ''), 'Unspecified') AS region,\n"
            "        country_name,\n"
            "        COUNT(*) AS notice_count\n"
            "    FROM procurement_staging\n"
            "    WHERE country_name IS NOT NULL\n"
            "    GROUP BY COALESCE(NULLIF(TRIM(region), ''), 'Unspecified'), country_name\n"
            ")\n"
            "SELECT\n"
            "    region,\n"
            "    country_name,\n"
            "    notice_count,\n"
            "    ROW_NUMBER() OVER (PARTITION BY region ORDER BY notice_count DESC, country_name ASC) AS row_num,\n"
            "    RANK() OVER (PARTITION BY region ORDER BY notice_count DESC) AS rank_pos,\n"
            "    DENSE_RANK() OVER (PARTITION BY region ORDER BY notice_count DESC) AS dense_rank_pos\n"
            "FROM regional_country_counts\n"
            "ORDER BY region ASC, row_num ASC;"
        ),
        "expected_structure": "Columns: region, country_name, notice_count, row_num (unique), rank_pos (gaps on ties), dense_rank_pos (no gaps).",
        "business_interpretation": "Identifies regional leaders (e.g., India in South Asia, Indonesia in East Asia and Pacific) and demonstrates tie-handling semantics.",
    },
    {
        "id": "q4_lag_running_total",
        "title": "Daily Publication Velocity & Cumulative Total (LAG + Running Total)",
        "concepts": ["CTE", "LAG", "Running Total", "Window Frame"],
        "business_question": "How many notices are published each day, what is the day-over-day change, and what is the cumulative total?",
        "sql": (
            "WITH daily_counts AS (\n"
            "    SELECT publication_date, COUNT(*) AS daily_notices\n"
            "    FROM procurement_staging\n"
            "    WHERE publication_date IS NOT NULL\n"
            "    GROUP BY publication_date\n"
            ")\n"
            "SELECT\n"
            "    publication_date,\n"
            "    daily_notices,\n"
            "    LAG(daily_notices) OVER (ORDER BY publication_date) AS prev_day_notices,\n"
            "    daily_notices - COALESCE(LAG(daily_notices) OVER (ORDER BY publication_date), daily_notices) AS day_over_day_delta,\n"
            "    SUM(daily_notices) OVER (ORDER BY publication_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total_notices\n"
            "FROM daily_counts\n"
            "ORDER BY publication_date ASC;"
        ),
        "expected_structure": "17 daily rows (2026-11-30 to 2026-12-16) with prev_day_notices, delta, and running_total reaching 2,000.",
        "business_interpretation": "Tracks daily publication spikes (e.g., 159 notices on 2026-12-01) and cumulative ingestion completeness.",
    },
    {
        "id": "q5_case_when_duration",
        "title": "Deadline Window Stratification (CASE WHEN Buckets)",
        "concepts": ["CASE WHEN", "GROUP BY", "Window Percentage"],
        "business_question": "How are procurement notices distributed across submission window durations, and how many have anomalous negative dates?",
        "sql": (
            "SELECT\n"
            "    duration_bucket,\n"
            "    COUNT(*) AS notice_count,\n"
            "    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_total\n"
            "FROM vw_procurement_cleaned\n"
            "GROUP BY duration_bucket\n"
            "ORDER BY notice_count DESC;"
        ),
        "expected_structure": "5 buckets: Same-Day (1,582 / 79.10%), Standard 15-30d (161), Short 1-14d (133), Extended >30d (123), Negative Anomaly (1).",
        "business_interpretation": "Confirms that 79.10% of notices are same-day (mostly Contract Awards) while 417 active bidding notices span 1–83 days.",
    },
]
