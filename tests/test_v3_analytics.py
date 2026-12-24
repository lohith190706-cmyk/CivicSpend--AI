"""Automated tests for V3.0 data cleaning, EDA aggregations, and statistical intelligence."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.clean_data import clean_procurement_dataframe
from scripts.generate_eda import compute_eda_summary
from scripts.generate_statistics import compute_descriptive_stats, run_chi_square_test


def _raw_fixture_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "id": 1,
                "project_id": "P1",
                "project_name": "Proj A",
                "bid_description": "Goods A",
                "country_code": "in",
                "country_name": "India",
                "region": "South Asia",
                "sector": "Health;Water Supply",
                "notice_type": "Invitation for Bids",
                "procurement_category": "Goods",
                "procurement_method": "Request for Bids",
                "publication_date": "01-Dec-2026",
                "deadline_date": "31-Dec-2026",
                "publication___fiscal_year": 2027,
                "publication___calendar_year": 2026,
                "url": "https://example.com/1",
            },
            {
                "id": 2,
                "project_id": "P2",
                "project_name": "Proj B",
                "bid_description": None,
                "country_code": None,
                "country_name": None,
                "region": "latin america and caribbean",
                "sector": None,
                "notice_type": "Contract Award",
                "procurement_category": "Works",
                "procurement_method": "Request for Quotations",
                "publication_date": "10-Dec-2026",
                "deadline_date": "05-Dec-2026",  # Negative duration anomaly
                "publication___fiscal_year": 2027,
                "publication___calendar_year": 2026,
                "url": "https://example.com/2",
            },
            {
                "id": 2,  # Duplicate ID
                "project_id": "P2",
                "project_name": "Proj B",
                "bid_description": None,
                "country_code": None,
                "country_name": None,
                "region": "latin america and caribbean",
                "sector": None,
                "notice_type": "Contract Award",
                "procurement_category": "Works",
                "procurement_method": "Request for Quotations",
                "publication_date": "10-Dec-2026",
                "deadline_date": "05-Dec-2026",
                "publication___fiscal_year": 2027,
                "publication___calendar_year": 2026,
                "url": "https://example.com/2",
            },
        ]
    )


def test_clean_procurement_dataframe_handles_missing_duplicates_and_dates() -> None:
    df = _raw_fixture_df()
    cleaned, excluded, investigation, summary = clean_procurement_dataframe(df, "fixture.json")

    assert summary["original_record_count"] == 3
    assert summary["cleaned_record_count"] == 2
    assert summary["excluded_record_count"] == 1
    assert excluded.iloc[0]["exclusion_reason"] == "duplicate_source_record_id"

    assert cleaned.iloc[0]["country_code_clean"] == "IN"
    assert cleaned.iloc[0]["primary_sector"] == "Health"
    assert cleaned.iloc[0]["deadline_duration_days"] == 30

    assert cleaned.iloc[1]["country_name_clean"] == "Unspecified"
    assert cleaned.iloc[1]["region_clean"] == "Latin America and Caribbean"
    assert cleaned.iloc[1]["date_relation_flag"] == "deadline_before_publication"
    assert len(investigation) == 1


def test_descriptive_stats_and_chi_square() -> None:
    s = pd.Series([0, 0, 10, 20, 30])
    res = compute_descriptive_stats(s, "duration")
    assert res["count"] == 5
    assert res["mean"] == 12.0
    assert res["median"] == 10.0
    assert res["min"] == 0.0
    assert res["max"] == 30.0

    df = pd.DataFrame(
        {
            "cat": ["A"] * 10 + ["B"] * 10,
            "method": ["M1"] * 9 + ["M2"] + ["M1"] + ["M2"] * 9,
        }
    )
    chi = run_chi_square_test(df, "cat", "method", "H0", "test")
    assert chi["executed"] is True
    assert chi["significant_at_alpha_0_05"] is True


def test_eda_summary_aggregations() -> None:
    cleaned, _, _, _ = clean_procurement_dataframe(_raw_fixture_df(), "fixture.json")
    eda = compute_eda_summary(cleaned)

    assert eda["overview"]["total_notices"] == 2
    assert eda["overview"]["unique_projects"] == 2
    assert eda["country_analysis"]["top_10_countries"]["India"] == 1
    assert "South Asia" in eda["regional_analysis"]["region_counts"]
    assert "Health" in eda["sector_analysis"]["top_15_primary_sectors"]
    assert eda["time_series"]["monthly_counts"]["2026-12"] == 2
    assert eda["deadline_analysis"]["invalid_negative_count"] == 1
