"""Validate raw procurement data against the World Bank DS00979 schema.

Separates valid records (data/processed/) from rejected records (data/rejected/)
with explicit rejection reasons, and writes a structured quality report.

Usage:
    python scripts/validate_data.py [--input data/raw/world_bank_procurement_notices_ds00979.json]
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.inspect_data import load_raw_dataframe

DEFAULT_INPUT = PROJECT_ROOT / "data" / "raw" / "world_bank_procurement_notices_ds00979.json"
DEFAULT_VALID_OUTPUT = PROJECT_ROOT / "data" / "processed" / "world_bank_ds00979_valid.csv"
DEFAULT_REJECTED_OUTPUT = PROJECT_ROOT / "data" / "rejected" / "world_bank_ds00979_rejected.csv"
DEFAULT_REPORT_OUTPUT = PROJECT_ROOT / "data" / "metadata" / "validation_report.json"

REQUIRED_COLUMNS = (
    "id",
    "project_id",
    "notice_type",
    "publication_date",
    "country_code",
    "url",
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("validate_data")


def parse_procurement_date(value: Any) -> date | None:
    """Parse World Bank date strings (e.g. '16-Sep-2005' or ISO YYYY-MM-DD)."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if not text or text.lower() in ("nan", "none", "null"):
        return None
    for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y"):
        try:
            return datetime.strptime(text[:19], fmt).date()
        except ValueError:
            continue
    return None


def parse_positive_int(value: Any) -> int | None:
    """Parse an integer identifier strictly."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        num = int(float(str(value).strip()))
        if num > 0 and float(str(value).strip()).is_integer():
            return num
    except (ValueError, TypeError):
        return None
    return None


def parse_year(value: Any) -> int | None:
    """Validate fiscal/calendar year values."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        year = int(float(str(value).strip()))
        if 1990 <= year <= 2035:
            return year
    except (ValueError, TypeError):
        return None
    return None


def is_valid_monetary_value(value: Any) -> bool:
    """Reusable monetary validator for procurement datasets with amount columns."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return False
    try:
        return float(str(value).replace(",", "").strip()) >= 0.0
    except (ValueError, TypeError):
        return False


def _clean_str(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if not text or text.lower() in ("nan", "none", "null"):
        return None
    return text


def validate_dataframe(df: pd.DataFrame, source_name: str = "unknown") -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Validate a procurement DataFrame and return (valid_df, rejected_df, report)."""
    missing_required = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_required:
        raise ValueError(f"Missing required dataset columns: {missing_required}")

    total_examined = len(df)
    missing_counts: dict[str, int] = {}
    for col in df.columns:
        empty_str = int((df[col].dropna().astype(str).str.strip() == "").sum())
        missing_counts[str(col)] = int(df[col].isna().sum()) + empty_str

    seen_ids: set[int] = set()
    valid_rows: list[dict[str, Any]] = []
    rejected_rows: list[dict[str, Any]] = []
    reason_counts: Counter[str] = Counter()

    invalid_date_count = 0
    invalid_numeric_count = 0
    duplicate_count = 0

    for row_dict in df.to_dict(orient="records"):
        reasons: list[str] = []

        rec_id = parse_positive_int(row_dict.get("id"))
        if rec_id is None:
            reasons.append("invalid_or_missing_id")
            invalid_numeric_count += 1
        elif rec_id in seen_ids:
            reasons.append("duplicate_source_record_id")
            duplicate_count += 1

        project_id = _clean_str(row_dict.get("project_id"))
        if project_id is None:
            reasons.append("missing_project_id")

        notice_type = _clean_str(row_dict.get("notice_type"))
        if notice_type is None:
            reasons.append("missing_notice_type")

        pub_date = parse_procurement_date(row_dict.get("publication_date"))
        if pub_date is None:
            reasons.append("invalid_or_missing_publication_date")
            invalid_date_count += 1

        raw_deadline = _clean_str(row_dict.get("deadline_date"))
        deadline_date = parse_procurement_date(raw_deadline) if raw_deadline is not None else None
        if raw_deadline is not None and deadline_date is None:
            reasons.append("invalid_deadline_date")
            invalid_date_count += 1

        raw_fy = _clean_str(row_dict.get("publication___fiscal_year"))
        fiscal_year = parse_year(raw_fy) if raw_fy is not None else None
        if raw_fy is not None and fiscal_year is None:
            reasons.append("invalid_fiscal_year")
            invalid_numeric_count += 1

        raw_cy = _clean_str(row_dict.get("publication___calendar_year"))
        calendar_year = parse_year(raw_cy) if raw_cy is not None else None
        if raw_cy is not None and calendar_year is None:
            reasons.append("invalid_calendar_year")
            invalid_numeric_count += 1

        if reasons:
            for r in reasons:
                reason_counts[r] += 1
            rejected_record = dict(row_dict)
            rejected_record["rejection_reason"] = ";".join(reasons)
            rejected_rows.append(rejected_record)
            continue

        assert rec_id is not None and pub_date is not None
        seen_ids.add(rec_id)
        valid_rows.append(
            {
                "source_record_id": rec_id,
                "project_id": project_id,
                "project_name": _clean_str(row_dict.get("project_name")),
                "bid_description": _clean_str(row_dict.get("bid_description")),
                "country_code": _clean_str(row_dict.get("country_code")),
                "country_name": _clean_str(row_dict.get("country_name")),
                "region": _clean_str(row_dict.get("region")),
                "sector": _clean_str(row_dict.get("sector")),
                "notice_type": notice_type,
                "procurement_category": _clean_str(row_dict.get("procurement_category")),
                "procurement_method": _clean_str(row_dict.get("procurement_method")),
                "publication_date": pub_date.isoformat(),
                "deadline_date": deadline_date.isoformat() if deadline_date else None,
                "publication_fiscal_year": fiscal_year,
                "publication_calendar_year": calendar_year,
                "source_url": _clean_str(row_dict.get("url")),
            }
        )

    valid_df = pd.DataFrame(valid_rows)
    rejected_df = pd.DataFrame(rejected_rows)

    report: dict[str, Any] = {
        "source_file": source_name,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "total_records_examined": total_examined,
        "valid_records": len(valid_df),
        "invalid_or_rejected_records": len(rejected_df),
        "duplicate_records": duplicate_count,
        "invalid_dates": invalid_date_count,
        "invalid_numerical_values": invalid_numeric_count,
        "monetary_columns_present": False,
        "missing_value_counts": missing_counts,
        "validation_errors": dict(reason_counts),
        "note": (
            "Structural and type validation passed for valid_records; "
            "factual accuracy depends on the authoritative World Bank DS00979 source."
        ),
    }
    return valid_df, rejected_df, report


def validate_file(
    input_path: Path = DEFAULT_INPUT,
    valid_output: Path = DEFAULT_VALID_OUTPUT,
    rejected_output: Path = DEFAULT_REJECTED_OUTPUT,
    report_output: Path = DEFAULT_REPORT_OUTPUT,
) -> dict[str, Any]:
    """Load raw dataset, run validation, and persist valid, rejected, and report artifacts."""
    df, _ = load_raw_dataframe(input_path)
    valid_df, rejected_df, report = validate_dataframe(df, source_name=input_path.name)

    valid_output.parent.mkdir(parents=True, exist_ok=True)
    rejected_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.parent.mkdir(parents=True, exist_ok=True)

    valid_df.to_csv(valid_output, index=False, encoding="utf-8")
    rejected_df.to_csv(rejected_output, index=False, encoding="utf-8")
    report_output.write_text(json.dumps(report, indent=2), encoding="utf-8")

    logger.info(
        "Validation complete: examined=%d valid=%d rejected=%d duplicates=%d",
        report["total_records_examined"],
        report["valid_records"],
        report["invalid_or_rejected_records"],
        report["duplicate_records"],
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate raw procurement dataset.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--valid-output", type=Path, default=DEFAULT_VALID_OUTPUT)
    parser.add_argument("--rejected-output", type=Path, default=DEFAULT_REJECTED_OUTPUT)
    parser.add_argument("--report-output", type=Path, default=DEFAULT_REPORT_OUTPUT)
    args = parser.parse_args()

    try:
        validate_file(
            input_path=args.input,
            valid_output=args.valid_output,
            rejected_output=args.rejected_output,
            report_output=args.report_output,
        )
        return 0
    except Exception as exc:
        logger.error("Validation failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
