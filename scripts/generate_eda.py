"""Generate V3.0 Exploratory Data Analysis (EDA) summaries and 12 visualizations.

Reads data/processed/cleaned_procurement_data.csv (and raw JSON for raw missingness),
writes data/processed/eda_summary.json, and saves 12 publication-grade PNG charts
under data/processed/visualizations/.

Usage:
    python scripts/generate_eda.py
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.inspect_data import load_raw_dataframe

DEFAULT_CLEANED_INPUT = PROJECT_ROOT / "data" / "processed" / "cleaned_procurement_data.csv"
DEFAULT_RAW_INPUT = PROJECT_ROOT / "data" / "raw" / "world_bank_procurement_notices_ds00979.json"
DEFAULT_EDA_OUTPUT = PROJECT_ROOT / "data" / "processed" / "eda_summary.json"
DEFAULT_VIZ_DIR = PROJECT_ROOT / "data" / "processed" / "visualizations"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("generate_eda")

sns.set_theme(style="whitegrid", palette="deep")


def compute_eda_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Compute all Section 5 EDA aggregations from cleaned procurement data."""
    total_notices = int(len(df))
    unique_projects = int(df["project_id"].nunique(dropna=True))
    countries_count = int(df.loc[df["country_name_clean"] != "Unspecified", "country_name_clean"].nunique())
    regions_count = int(df.loc[df["region_clean"] != "Unspecified", "region_clean"].nunique())
    sectors_count = int(df.loc[df["primary_sector"] != "Unspecified", "primary_sector"].nunique())
    notice_types_count = int(df["notice_type_clean"].nunique())
    methods_count = int(df.loc[df["procurement_method_clean"] != "Unspecified", "procurement_method_clean"].nunique())

    pub_dates = pd.to_datetime(df["publication_date"], errors="coerce")
    date_min = pub_dates.min().date().isoformat() if not pub_dates.dropna().empty else None
    date_max = pub_dates.max().date().isoformat() if not pub_dates.dropna().empty else None

    country_counts = df["country_name_clean"].value_counts()
    region_counts = df["region_clean"].value_counts()
    sector_counts = df["primary_sector"].value_counts()
    method_counts = df["procurement_method_clean"].value_counts()
    notice_counts = df["notice_type_clean"].value_counts()

    monthly_trends = df["publication_year_month"].value_counts().sort_index().to_dict()
    quarterly_trends = df["publication_quarter"].value_counts().sort_index().to_dict()
    yearly_trends = (
        df["publication_calendar_year"].dropna().astype(int).value_counts().sort_index().to_dict()
    )

    valid_dur = df.loc[
        df["deadline_duration_days"].notna() & (df["deadline_duration_days"] >= 0),
        "deadline_duration_days",
    ]
    deadline_summary = {
        "valid_count": int(len(valid_dur)),
        "invalid_negative_count": int((df["date_relation_flag"] == "deadline_before_publication").sum()),
        "missing_deadline_count": int((df["date_relation_flag"] == "missing_deadline").sum()),
        "mean_days": round(float(valid_dur.mean()), 2) if not valid_dur.empty else None,
        "median_days": round(float(valid_dur.median()), 2) if not valid_dur.empty else None,
        "min_days": int(valid_dur.min()) if not valid_dur.empty else None,
        "max_days": int(valid_dur.max()) if not valid_dur.empty else None,
    }

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "overview": {
            "total_notices": total_notices,
            "unique_projects": unique_projects,
            "countries_represented": countries_count,
            "regions_represented": regions_count,
            "primary_sectors_represented": sectors_count,
            "notice_types_count": notice_types_count,
            "procurement_methods_count": methods_count,
            "date_range": {"min_publication_date": date_min, "max_publication_date": date_max},
        },
        "country_analysis": {
            "top_10_countries": country_counts.head(10).to_dict(),
            "lowest_10_countries": country_counts.tail(10).to_dict(),
        },
        "regional_analysis": {
            "region_counts": region_counts.to_dict(),
            "region_by_notice_type": pd.crosstab(df["region_clean"], df["notice_type_clean"]).to_dict(),
        },
        "sector_analysis": {
            "top_15_primary_sectors": sector_counts.head(15).to_dict(),
        },
        "procurement_method_analysis": {
            "method_counts": method_counts.to_dict(),
            "method_by_category": pd.crosstab(
                df["procurement_method_clean"], df["procurement_category_clean"]
            ).to_dict(),
        },
        "notice_type_analysis": {
            "notice_type_counts": notice_counts.to_dict(),
        },
        "time_series": {
            "monthly_counts": monthly_trends,
            "quarterly_counts": quarterly_trends,
            "yearly_counts": {str(k): int(v) for k, v in yearly_trends.items()},
        },
        "deadline_analysis": deadline_summary,
    }


def _save_fig(fig: plt.Figure, out_path: Path) -> str:
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out_path.name


def generate_visualizations(
    df: pd.DataFrame,
    raw_df: pd.DataFrame | None = None,
    viz_dir: Path = DEFAULT_VIZ_DIR,
) -> list[str]:
    """Generate and save all 12 required EDA charts under viz_dir."""
    viz_dir.mkdir(parents=True, exist_ok=True)
    generated: list[str] = []

    # 1. Procurement notices by country (Top 15 excluding Unspecified)
    fig, ax = plt.subplots(figsize=(10, 6))
    top_countries = df.loc[df["country_name_clean"] != "Unspecified", "country_name_clean"].value_counts().head(15)
    top_countries.sort_values().plot(kind="barh", ax=ax, color="#1d4ed8")
    ax.set_title("Top 15 Countries by Procurement Notice Count (DS00979)")
    ax.set_xlabel("Number of Procurement Notices")
    ax.set_ylabel("Country")
    generated.append(_save_fig(fig, viz_dir / "01_notices_by_country.png"))

    # 2. Procurement notices by region
    fig, ax = plt.subplots(figsize=(10, 5))
    reg_counts = df["region_clean"].value_counts()
    reg_counts.sort_values().plot(kind="barh", ax=ax, color="#0f766e")
    ax.set_title("Procurement Notices by World Bank Region")
    ax.set_xlabel("Number of Procurement Notices")
    ax.set_ylabel("Region")
    generated.append(_save_fig(fig, viz_dir / "02_notices_by_region.png"))

    # 3. Sector distribution (Top 12 primary sectors excluding Unspecified)
    fig, ax = plt.subplots(figsize=(10, 6))
    top_sectors = df.loc[df["primary_sector"] != "Unspecified", "primary_sector"].value_counts().head(12)
    top_sectors.sort_values().plot(kind="barh", ax=ax, color="#4338ca")
    ax.set_title("Top 12 Primary Sectors by Procurement Notice Count")
    ax.set_xlabel("Number of Procurement Notices")
    ax.set_ylabel("Primary Sector")
    generated.append(_save_fig(fig, viz_dir / "03_sector_distribution.png"))

    # 4. Procurement method distribution
    fig, ax = plt.subplots(figsize=(10, 5))
    method_counts = df["procurement_method_clean"].value_counts()
    method_counts.sort_values().plot(kind="barh", ax=ax, color="#b45309")
    ax.set_title("Distribution of Procurement Methods")
    ax.set_xlabel("Number of Procurement Notices")
    ax.set_ylabel("Procurement Method")
    generated.append(_save_fig(fig, viz_dir / "04_procurement_method_distribution.png"))

    # 5. Notice type distribution
    fig, ax = plt.subplots(figsize=(9, 5))
    nt_counts = df["notice_type_clean"].value_counts()
    nt_counts.sort_values().plot(kind="barh", ax=ax, color="#0f172a")
    ax.set_title("Distribution of Procurement Notice Types")
    ax.set_xlabel("Number of Procurement Notices")
    ax.set_ylabel("Notice Type")
    generated.append(_save_fig(fig, viz_dir / "05_notice_type_distribution.png"))

    # 6. Monthly publication trends
    fig, ax = plt.subplots(figsize=(9, 4.5))
    monthly = df["publication_year_month"].value_counts().sort_index()
    monthly.plot(kind="bar", ax=ax, color="#2563eb")
    ax.set_title("Monthly Procurement Notice Publication Trends")
    ax.set_xlabel("Publication Month (YYYY-MM)")
    ax.set_ylabel("Notice Count")
    plt.xticks(rotation=0)
    generated.append(_save_fig(fig, viz_dir / "06_monthly_publication_trends.png"))

    # 7. Yearly publication trends
    fig, ax = plt.subplots(figsize=(8, 4.5))
    yearly = df["publication_calendar_year"].dropna().astype(int).value_counts().sort_index()
    yearly.plot(kind="bar", ax=ax, color="#0284c7")
    ax.set_title("Calendar Year Procurement Notice Publication Trends")
    ax.set_xlabel("Calendar Year")
    ax.set_ylabel("Notice Count")
    plt.xticks(rotation=0)
    generated.append(_save_fig(fig, viz_dir / "07_yearly_publication_trends.png"))

    # 8. Deadline duration distribution
    fig, ax = plt.subplots(figsize=(10, 5))
    valid_dur = df.loc[
        df["deadline_duration_days"].notna() & (df["deadline_duration_days"] >= 0),
        "deadline_duration_days",
    ]
    sns.histplot(valid_dur, bins=30, kde=True, ax=ax, color="#0d9488")
    if not valid_dur.empty:
        ax.axvline(valid_dur.median(), color="#dc2626", linestyle="--", label=f"Median: {valid_dur.median():.1f} days")
        ax.axvline(valid_dur.mean(), color="#f59e0b", linestyle="-.", label=f"Mean: {valid_dur.mean():.1f} days")
        ax.legend()
    ax.set_title("Publication-to-Deadline Duration Distribution (Valid Non-Negative Days)")
    ax.set_xlabel("Duration (Days)")
    ax.set_ylabel("Frequency")
    generated.append(_save_fig(fig, viz_dir / "08_deadline_duration_distribution.png"))

    # 9. Missing-value heatmap (on raw DataFrame if available, else cleaned)
    fig, ax = plt.subplots(figsize=(11, 5))
    target_df = raw_df if raw_df is not None else df
    sample_for_heatmap = target_df.iloc[:: max(1, len(target_df) // 200)].isna()
    sns.heatmap(sample_for_heatmap.T, cbar=False, cmap="YlOrRd", ax=ax)
    ax.set_title("Missing-Value Pattern Heatmap (Sampled Rows Across Raw Columns)")
    ax.set_xlabel("Sampled Record Index")
    ax.set_ylabel("Column")
    generated.append(_save_fig(fig, viz_dir / "09_missing_value_heatmap.png"))

    # 10. Country-sector comparison (Top 10 countries x Top 8 primary sectors)
    fig, ax = plt.subplots(figsize=(11, 6))
    sub_cs = df[(df["country_name_clean"] != "Unspecified") & (df["primary_sector"] != "Unspecified")]
    top_c10 = sub_cs["country_name_clean"].value_counts().head(10).index
    top_s8 = sub_cs["primary_sector"].value_counts().head(8).index
    ct_cs = pd.crosstab(
        sub_cs.loc[sub_cs["country_name_clean"].isin(top_c10), "country_name_clean"],
        sub_cs.loc[sub_cs["primary_sector"].isin(top_s8), "primary_sector"],
    )
    sns.heatmap(ct_cs, annot=True, fmt="d", cmap="Blues", ax=ax)
    ax.set_title("Country vs. Primary Sector Notice Counts (Top 10 Countries x Top 8 Sectors)")
    ax.set_xlabel("Primary Sector")
    ax.set_ylabel("Country")
    generated.append(_save_fig(fig, viz_dir / "10_country_sector_comparison.png"))

    # 11. Procurement method comparison across procurement categories
    fig, ax = plt.subplots(figsize=(11, 6))
    ct_mc = pd.crosstab(df["procurement_method_clean"], df["procurement_category_clean"])
    ct_mc.plot(kind="barh", stacked=True, ax=ax, colormap="tab20")
    ax.set_title("Procurement Method Comparison by Procurement Category")
    ax.set_xlabel("Number of Notices")
    ax.set_ylabel("Procurement Method")
    ax.legend(title="Category", bbox_to_anchor=(1.02, 1), loc="upper left")
    generated.append(_save_fig(fig, viz_dir / "11_procurement_method_comparison.png"))

    # 12. Regional comparison across notice types
    fig, ax = plt.subplots(figsize=(11, 6))
    ct_rn = pd.crosstab(df["region_clean"], df["notice_type_clean"])
    sns.heatmap(ct_rn, annot=True, fmt="d", cmap="Greens", ax=ax)
    ax.set_title("Regional Comparison by Procurement Notice Type")
    ax.set_xlabel("Notice Type")
    ax.set_ylabel("World Bank Region")
    generated.append(_save_fig(fig, viz_dir / "12_regional_comparison.png"))

    logger.info("Generated %d charts in %s", len(generated), viz_dir)
    return generated


def run_eda_pipeline(
    cleaned_input: Path = DEFAULT_CLEANED_INPUT,
    raw_input: Path = DEFAULT_RAW_INPUT,
    eda_output: Path = DEFAULT_EDA_OUTPUT,
    viz_dir: Path = DEFAULT_VIZ_DIR,
) -> dict[str, Any]:
    if not cleaned_input.exists():
        raise FileNotFoundError(f"Cleaned dataset not found: {cleaned_input}")
    df = pd.read_csv(cleaned_input, encoding="utf-8", low_memory=False)
    raw_df = load_raw_dataframe(raw_input)[0] if raw_input.exists() else None

    summary = compute_eda_summary(df)
    charts = generate_visualizations(df, raw_df=raw_df, viz_dir=viz_dir)
    summary["visualizations_generated"] = charts

    eda_output.parent.mkdir(parents=True, exist_ok=True)
    eda_output.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logger.info("EDA summary written to %s", eda_output)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate V3.0 EDA summary and visualizations.")
    parser.add_argument("--cleaned-input", type=Path, default=DEFAULT_CLEANED_INPUT)
    parser.add_argument("--raw-input", type=Path, default=DEFAULT_RAW_INPUT)
    args = parser.parse_args()
    try:
        run_eda_pipeline(cleaned_input=args.cleaned_input, raw_input=args.raw_input)
        return 0
    except Exception as exc:
        logger.error("EDA generation failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
