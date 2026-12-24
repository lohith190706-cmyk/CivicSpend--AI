"""Reproducible V3.0 data cleaning and preprocessing pipeline.

Reads the authentic raw World Bank DS00979 dataset without modifying it,
standardizes categorical labels and dates, flags date-relationship anomalies
and duration outliers, separates excluded/investigation records, and writes
cleaned outputs to data/processed/.

Usage:
    python scripts/clean_data.py
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.inspect_data import load_raw_dataframe
from scripts.validate_data import parse_positive_int, parse_procurement_date, parse_year

DEFAULT_RAW_INPUT = PROJECT_ROOT / "data" / "raw" / "world_bank_procurement_notices_ds00979.json"
DEFAULT_CLEANED_OUTPUT = PROJECT_ROOT / "data" / "processed" / "cleaned_procurement_data.csv"
DEFAULT_EXCLUDED_OUTPUT = PROJECT_ROOT / "data" / "processed" / "excluded_procurement_records.csv"
DEFAULT_INVESTIGATION_OUTPUT = PROJECT_ROOT / "data" / "processed" / "investigation_procurement_records.csv"
DEFAULT_QUALITY_SUMMARY_OUTPUT = PROJECT_ROOT / "data" / "processed" / "data_quality_summary.json"

REGION_NORMALIZATION = {
    "east asia and pacific": "East Asia and Pacific",
    "europe and central asia": "Europe and Central Asia",
    "latin america and caribbean": "Latin America and Caribbean",
    "middle east and north africa": "Middle East and North Africa",
    "south asia": "South Asia",
    "sub-saharan africa": "Sub-Saharan Africa",
    "eastern and southern africa": "Eastern and Southern Africa",
    "western and central africa": "Western and Central Africa",
    "other": "Other",
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("clean_data")


def _clean_text(value: Any, fallback: str | None = None) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return fallback
    text = " ".join(str(value).strip().split())
    if not text or text.lower() in ("nan", "none", "null"):
        return fallback
    return text


def _normalize_region(value: Any) -> str:
    cleaned = _clean_text(value)
    if cleaned is None:
        return "Unspecified"
    return REGION_NORMALIZATION.get(cleaned.lower(), cleaned)


def _extract_primary_sector(value: Any) -> str:
    cleaned = _clean_text(value)
    if cleaned is None:
        return "Unspecified"
    first = cleaned.split(";")[0].strip()
    return first if first else "Unspecified"


def clean_procurement_dataframe(
    df: pd.DataFrame,
    source_name: str = "world_bank_procurement_notices_ds00979.json",
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Clean and standardize raw DS00979 DataFrame into cleaned, excluded, and investigation sets."""
    original_count = int(len(df))
    missing_before = {
        str(col): int(df[col].isna().sum() + (df[col].dropna().astype(str).str.strip() == "").sum())
        for col in df.columns
    }

    seen_ids: set[int] = set()
    cleaned_rows: list[dict[str, Any]] = []
    excluded_rows: list[dict[str, Any]] = []

    for row in df.to_dict(orient="records"):
        reasons: list[str] = []
        rec_id = parse_positive_int(row.get("id"))
        if rec_id is None:
            reasons.append("invalid_or_missing_id")
        elif rec_id in seen_ids:
            reasons.append("duplicate_source_record_id")

        project_id = _clean_text(row.get("project_id"))
        if project_id is None:
            reasons.append("missing_project_id")

        pub_date = parse_procurement_date(row.get("publication_date"))
        if pub_date is None:
            reasons.append("invalid_or_missing_publication_date")

        raw_deadline = _clean_text(row.get("deadline_date"))
        deadline_date = parse_procurement_date(raw_deadline) if raw_deadline is not None else None
        if raw_deadline is not None and deadline_date is None:
            reasons.append("invalid_deadline_date")

        if reasons:
            excluded = dict(row)
            excluded["exclusion_reason"] = ";".join(reasons)
            excluded_rows.append(excluded)
            continue

        assert rec_id is not None and pub_date is not None
        seen_ids.add(rec_id)

        duration_days: int | None = None
        date_relation_flag = "valid"
        if deadline_date is not None:
            duration_days = (deadline_date - pub_date).days
            if duration_days < 0:
                date_relation_flag = "deadline_before_publication"
        else:
            date_relation_flag = "missing_deadline"

        country_code_raw = _clean_text(row.get("country_code"))
        country_name_raw = _clean_text(row.get("country_name"))

        cleaned_rows.append(
            {
                "source_record_id": rec_id,
                "project_id": project_id,
                "project_name": _clean_text(row.get("project_name"), "Unspecified"),
                "bid_description": _clean_text(row.get("bid_description"), "Unspecified"),
                "country_code": country_code_raw,
                "country_code_clean": country_code_raw.upper() if country_code_raw else "UNSPECIFIED",
                "country_name": country_name_raw,
                "country_name_clean": country_name_raw if country_name_raw else "Unspecified",
                "region": _clean_text(row.get("region")),
                "region_clean": _normalize_region(row.get("region")),
                "sector": _clean_text(row.get("sector")),
                "primary_sector": _extract_primary_sector(row.get("sector")),
                "notice_type": _clean_text(row.get("notice_type")),
                "notice_type_clean": _clean_text(row.get("notice_type"), "Unspecified"),
                "procurement_category": _clean_text(row.get("procurement_category")),
                "procurement_category_clean": _clean_text(row.get("procurement_category"), "Unspecified"),
                "procurement_method": _clean_text(row.get("procurement_method")),
                "procurement_method_clean": _clean_text(row.get("procurement_method"), "Unspecified"),
                "publication_date": pub_date.isoformat(),
                "publication_year_month": pub_date.strftime("%Y-%m"),
                "publication_quarter": f"{pub_date.year}-Q{(pub_date.month - 1) // 3 + 1}",
                "deadline_date": deadline_date.isoformat() if deadline_date else None,
                "deadline_duration_days": duration_days,
                "date_relation_flag": date_relation_flag,
                "publication_fiscal_year": parse_year(row.get("publication___fiscal_year")),
                "publication_calendar_year": parse_year(row.get("publication___calendar_year")),
                "source_url": _clean_text(row.get("url")),
            }
        )

    cleaned_df = pd.DataFrame(cleaned_rows)
    excluded_df = pd.DataFrame(excluded_rows)

    # Outlier detection on valid non-negative deadline durations via IQR rule
    iqr_bounds: dict[str, float | None] = {"q1": None, "q3": None, "iqr": None, "upper_fence": None}
    if not cleaned_df.empty:
        valid_durations = cleaned_df.loc[
            cleaned_df["deadline_duration_days"].notna() & (cleaned_df["deadline_duration_days"] >= 0),
            "deadline_duration_days",
        ]
        if len(valid_durations) >= 4:
            q1 = float(np.percentile(valid_durations, 25))
            q3 = float(np.percentile(valid_durations, 75))
            iqr = q3 - q1
            upper_fence = q3 + 1.5 * iqr
            iqr_bounds = {
                "q1": round(q1, 2),
                "q3": round(q3, 2),
                "iqr": round(iqr, 2),
                "upper_fence": round(upper_fence, 2),
            }
            cleaned_df["is_duration_outlier"] = (
                cleaned_df["deadline_duration_days"].notna()
                & (cleaned_df["deadline_duration_days"] > upper_fence)
            )
        else:
            cleaned_df["is_duration_outlier"] = False

        investigation_mask = (
            (cleaned_df["date_relation_flag"] == "deadline_before_publication")
            | cleaned_df["is_duration_outlier"]
        )
        investigation_df = cleaned_df.loc[investigation_mask].copy()
    else:
        investigation_df = pd.DataFrame()

    negative_duration_count = (
        int((cleaned_df["date_relation_flag"] == "deadline_before_publication").sum())
        if not cleaned_df.empty
        else 0
    )
    outlier_count = (
        int(cleaned_df["is_duration_outlier"].sum())
        if not cleaned_df.empty and "is_duration_outlier" in cleaned_df.columns
        else 0
    )

    quality_summary: dict[str, Any] = {
        "source_file": source_name,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "original_record_count": original_count,
        "cleaned_record_count": int(len(cleaned_df)),
        "excluded_record_count": int(len(excluded_df)),
        "investigation_record_count": int(len(investigation_df)),
        "missing_values_raw": missing_before,
        "date_relationship_checks": {
            "valid_non_negative_durations": int(
                (cleaned_df["deadline_duration_days"].notna() & (cleaned_df["deadline_duration_days"] >= 0)).sum()
            )
            if not cleaned_df.empty
            else 0,
            "deadline_before_publication_count": negative_duration_count,
            "missing_deadline_count": int((cleaned_df["date_relation_flag"] == "missing_deadline").sum())
            if not cleaned_df.empty
            else 0,
        },
        "duration_outlier_rule": {
            "method": "1.5 * IQR upper fence on non-negative deadline_duration_days",
            **iqr_bounds,
            "outlier_count": outlier_count,
        },
    }
    return cleaned_df, excluded_df, investigation_df, quality_summary


def run_cleaning_pipeline(
    input_path: Path = DEFAULT_RAW_INPUT,
    cleaned_output: Path = DEFAULT_CLEANED_OUTPUT,
    excluded_output: Path = DEFAULT_EXCLUDED_OUTPUT,
    investigation_output: Path = DEFAULT_INVESTIGATION_OUTPUT,
    quality_summary_output: Path = DEFAULT_QUALITY_SUMMARY_OUTPUT,
) -> dict[str, Any]:
    """Execute cleaning pipeline and persist all outputs."""
    df, _ = load_raw_dataframe(input_path)
    cleaned_df, excluded_df, investigation_df, summary = clean_procurement_dataframe(
        df, source_name=input_path.name
    )

    for out_path in (cleaned_output, excluded_output, investigation_output, quality_summary_output):
        out_path.parent.mkdir(parents=True, exist_ok=True)

    cleaned_df.to_csv(cleaned_output, index=False, encoding="utf-8")
    excluded_df.to_csv(excluded_output, index=False, encoding="utf-8")
    investigation_df.to_csv(investigation_output, index=False, encoding="utf-8")
    quality_summary_output.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    logger.info(
        "Cleaning complete: original=%d cleaned=%d excluded=%d investigation=%d",
        summary["original_record_count"],
        summary["cleaned_record_count"],
        summary["excluded_record_count"],
        summary["investigation_record_count"],
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Clean and preprocess raw DS00979 procurement dataset.")
    parser.add_argument("--input", type=Path, default=DEFAULT_RAW_INPUT)
    args = parser.parse_args()
    try:
        run_cleaning_pipeline(input_path=args.input)
        return 0
    except Exception as exc:
        logger.error("Cleaning failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
