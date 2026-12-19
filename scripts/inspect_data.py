"""Inspect raw procurement dataset files and generate a structural profile.

Usage:
    python scripts/inspect_data.py [--input data/raw/world_bank_procurement_notices_ds00979.json]
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = PROJECT_ROOT / "data" / "raw" / "world_bank_procurement_notices_ds00979.json"
DEFAULT_PROFILE_OUTPUT = PROJECT_ROOT / "data" / "metadata" / "dataset_profile.json"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("inspect_data")


def detect_file_format(file_path: Path) -> str:
    """Detect supported file format from extension and content."""
    if not file_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")
    suffix = file_path.suffix.lower()
    if suffix == ".json":
        return "json"
    if suffix == ".csv":
        return "csv"
    raise ValueError(f"Unsupported file format '{suffix}'. Expected .json or .csv.")


def load_raw_dataframe(file_path: Path) -> tuple[pd.DataFrame, str]:
    """Load a raw JSON or CSV procurement file into a DataFrame without altering the file."""
    fmt = detect_file_format(file_path)
    if fmt == "json":
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(payload, dict) and "records" in payload:
            records = payload["records"]
        elif isinstance(payload, dict) and "data" in payload:
            records = payload["data"]
        elif isinstance(payload, list):
            records = payload
        else:
            raise ValueError("JSON file does not contain a list or 'records'/'data' array.")
        return pd.DataFrame(records), fmt

    # CSV with encoding fallback
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(file_path, encoding=encoding, low_memory=False), fmt
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("utf-8", b"", 0, 1, f"Unable to decode CSV file {file_path}")


def inspect_dataframe(df: pd.DataFrame, file_format: str, source_name: str) -> dict[str, Any]:
    """Generate profiling metrics for a loaded DataFrame."""
    total_rows = int(len(df))
    columns_info: list[dict[str, Any]] = []

    for col in df.columns:
        series = df[col]
        missing_count = int(series.isna().sum() + (series.astype(str).str.strip() == "").sum() - series.isna().sum())
        # Avoid double-counting NaNs when checking empty strings
        empty_str_count = int((series.dropna().astype(str).str.strip() == "").sum())
        total_missing = int(series.isna().sum()) + empty_str_count
        missing_pct = round((total_missing / total_rows) * 100, 2) if total_rows > 0 else 0.0
        sample_vals = [str(v) for v in series.dropna().head(2).tolist()]
        columns_info.append(
            {
                "name": str(col),
                "dtype": str(series.dtype),
                "missing_count": total_missing,
                "missing_percentage": missing_pct,
                "unique_count": int(series.nunique(dropna=True)),
                "sample_values": sample_vals,
            }
        )

    duplicate_full_rows = int(df.duplicated().sum()) if total_rows > 0 else 0
    duplicate_id_rows = int(df.duplicated(subset=["id"]).sum()) if "id" in df.columns and total_rows > 0 else 0

    sample_records = json.loads(df.head(3).to_json(orient="records")) if total_rows > 0 else []

    return {
        "source_file": source_name,
        "file_format": file_format,
        "inspected_at": datetime.now(timezone.utc).isoformat(),
        "total_records": total_rows,
        "column_count": int(len(df.columns)),
        "columns": columns_info,
        "duplicate_full_rows": duplicate_full_rows,
        "duplicate_id_rows": duplicate_id_rows,
        "sample_records": sample_records,
    }


def inspect_file(
    input_path: Path = DEFAULT_INPUT,
    output_path: Path = DEFAULT_PROFILE_OUTPUT,
) -> dict[str, Any]:
    """Inspect a raw dataset file and write its profile JSON."""
    df, fmt = load_raw_dataframe(input_path)
    profile = inspect_dataframe(df, fmt, input_path.name)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(profile, indent=2, default=str), encoding="utf-8")
    logger.info(
        "Inspected %s (%s): %d records, %d columns, %d duplicate IDs.",
        input_path.name,
        fmt,
        profile["total_records"],
        profile["column_count"],
        profile["duplicate_id_rows"],
    )
    return profile


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect raw procurement dataset structure and quality.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Path to raw JSON/CSV dataset.")
    parser.add_argument("--output", type=Path, default=DEFAULT_PROFILE_OUTPUT, help="Path to write profile JSON.")
    args = parser.parse_args()

    try:
        inspect_file(input_path=args.input, output_path=args.output)
        return 0
    except Exception as exc:
        logger.error("Inspection failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
