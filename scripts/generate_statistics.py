"""Generate descriptive statistics and hypothesis-driven statistical tests.

Reads data/processed/cleaned_procurement_data.csv and writes
data/processed/statistical_summary.json.

Usage:
    python scripts/generate_statistics.py
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CLEANED_INPUT = PROJECT_ROOT / "data" / "processed" / "cleaned_procurement_data.csv"
DEFAULT_STATS_OUTPUT = PROJECT_ROOT / "data" / "processed" / "statistical_summary.json"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("generate_statistics")


def _chi2_sf(x: float, df: int) -> float:
    """Compute exact upper-tail p-value (survival function) for chi-square(df)."""
    if x <= 0.0:
        return 1.0
    a = df / 2.0
    z = x / 2.0

    # Regularized upper incomplete gamma Q(a, z) via series (z < a + 1) or continued fraction
    if z < a + 1.0:
        ap = a
        term = 1.0 / a
        total = term
        for _ in range(200):
            ap += 1.0
            term *= z / ap
            total += term
            if abs(term) < abs(total) * 1e-14:
                break
        p_lower = total * math.exp(-z + a * math.log(z) - math.lgamma(a))
        return max(0.0, min(1.0, 1.0 - p_lower))

    # Lentz's continued fraction for Q(a, z)
    tiny = 1e-30
    b = z + 1.0 - a
    c = 1.0 / tiny
    d = 1.0 / b
    h = d
    for i in range(1, 200):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-14:
            break
    return max(0.0, min(1.0, math.exp(-z + a * math.log(z) - math.lgamma(a)) * h))


def compute_descriptive_stats(series: pd.Series, name: str) -> dict[str, Any]:
    """Compute comprehensive descriptive statistics for a numeric series."""
    clean = pd.to_numeric(series, errors="coerce").dropna()
    n = int(len(clean))
    if n == 0:
        return {"variable": name, "count": 0, "note": "No valid numeric observations."}

    mean_val = float(clean.mean())
    median_val = float(clean.median())
    mode_series = clean.mode()
    mode_val = float(mode_series.iloc[0]) if not mode_series.empty else None
    std_val = float(clean.std(ddof=1)) if n > 1 else 0.0
    var_val = float(clean.var(ddof=1)) if n > 1 else 0.0
    min_val = float(clean.min())
    max_val = float(clean.max())
    q1 = float(np.percentile(clean, 25))
    q3 = float(np.percentile(clean, 75))
    iqr = q3 - q1

    ci_95: list[float] | None = None
    if n > 1 and std_val > 0:
        se = std_val / math.sqrt(n)
        # Normal approximation z=1.96 for large n>=30, conservative t-multiplier 2.09 for smaller n
        z_mult = 1.959964 if n >= 30 else 2.093
        margin = z_mult * se
        ci_95 = [round(mean_val - margin, 4), round(mean_val + margin, 4)]

    return {
        "variable": name,
        "count": n,
        "mean": round(mean_val, 4),
        "median": round(median_val, 4),
        "mode": round(mode_val, 4) if mode_val is not None else None,
        "std_dev": round(std_val, 4),
        "variance": round(var_val, 4),
        "min": round(min_val, 4),
        "max": round(max_val, 4),
        "q1": round(q1, 4),
        "q3": round(q3, 4),
        "iqr": round(iqr, 4),
        "mean_95_ci": ci_95,
    }


def run_chi_square_test(
    df: pd.DataFrame,
    col_a: str,
    col_b: str,
    hypothesis: str,
    rationale: str,
    top_n_a: int = 8,
    top_n_b: int = 6,
) -> dict[str, Any]:
    """Run a Chi-Square test of independence on two categorical columns."""
    subset = df[[col_a, col_b]].dropna()
    subset = subset[(subset[col_a] != "Unspecified") & (subset[col_b] != "Unspecified")]
    if subset.empty:
        return {"test": f"Chi-Square ({col_a} vs {col_b})", "executed": False, "reason": "Insufficient non-unspecified data."}

    top_a = subset[col_a].value_counts().head(top_n_a).index
    top_b = subset[col_b].value_counts().head(top_n_b).index
    filtered = subset[subset[col_a].isin(top_a) & subset[col_b].isin(top_b)]
    contingency = pd.crosstab(filtered[col_a], filtered[col_b])

    if contingency.shape[0] < 2 or contingency.shape[1] < 2:
        return {"test": f"Chi-Square ({col_a} vs {col_b})", "executed": False, "reason": "Fewer than 2 categories after filtering."}

    observed = contingency.to_numpy(dtype=float)
    row_totals = observed.sum(axis=1, keepdims=True)
    col_totals = observed.sum(axis=0, keepdims=True)
    n_obs = float(observed.sum())
    expected = (row_totals @ col_totals) / n_obs

    chi2 = float(np.sum(((observed - expected) ** 2) / expected))
    dof = int((contingency.shape[0] - 1) * (contingency.shape[1] - 1))
    p_val = _chi2_sf(chi2, dof)

    low_expected_cells = int((expected < 5).sum())
    total_cells = int(expected.size)
    low_expected_pct = round((low_expected_cells / total_cells) * 100, 2) if total_cells > 0 else 0.0

    min_dim = min(contingency.shape) - 1
    cramers_v = math.sqrt(chi2 / (n_obs * min_dim)) if n_obs > 0 and min_dim > 0 else 0.0

    return {
        "test": f"Chi-Square Test of Independence ({col_a} vs {col_b})",
        "executed": True,
        "hypothesis": hypothesis,
        "suitability_rationale": rationale,
        "sample_size": int(n_obs),
        "contingency_shape": list(contingency.shape),
        "chi2_statistic": round(chi2, 4),
        "degrees_of_freedom": dof,
        "p_value": p_val,
        "significant_at_alpha_0_05": bool(p_val < 0.05),
        "cramers_v": round(cramers_v, 4),
        "expected_cells_below_5_pct": low_expected_pct,
        "limitations": (
            "Chi-square tests statistical association, not causation. "
            f"{low_expected_pct}% of expected cells are < 5 (Cochran guideline recommends <= 20%). "
            "Categories were restricted to the most frequent levels to avoid extreme sparsity."
        ),
    }


def _kruskal_wallis_test(groups: list[np.ndarray]) -> tuple[float, float]:
    """Compute tie-corrected Kruskal-Wallis H statistic and chi-square p-value."""
    all_vals = np.concatenate(groups)
    n_total = len(all_vals)
    ranks = pd.Series(all_vals).rank(method="average").to_numpy()

    offset = 0
    rank_sum_sq = 0.0
    for grp in groups:
        k = len(grp)
        grp_ranks = ranks[offset : offset + k]
        rank_sum_sq += (float(np.sum(grp_ranks)) ** 2) / k
        offset += k

    h_uncorrected = (12.0 / (n_total * (n_total + 1.0))) * rank_sum_sq - 3.0 * (n_total + 1.0)
    _, counts = np.unique(all_vals, return_counts=True)
    tie_denom = 1.0 - float(np.sum(counts**3 - counts)) / (n_total**3 - n_total)
    h_stat = h_uncorrected / tie_denom if tie_denom > 0 else h_uncorrected
    p_val = _chi2_sf(h_stat, len(groups) - 1)
    return h_stat, p_val


def generate_statistical_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Compute descriptive statistics, frequency distributions, and hypothesis tests."""
    valid_durations = df.loc[
        df["deadline_duration_days"].notna() & (df["deadline_duration_days"] >= 0),
        "deadline_duration_days",
    ]

    descriptive = {
        "deadline_duration_days_valid": compute_descriptive_stats(
            valid_durations, "deadline_duration_days (valid >= 0)"
        ),
        "publication_fiscal_year": compute_descriptive_stats(
            df["publication_fiscal_year"], "publication_fiscal_year"
        ),
        "publication_calendar_year": compute_descriptive_stats(
            df["publication_calendar_year"], "publication_calendar_year"
        ),
    }

    freq_cols = [
        "region_clean",
        "notice_type_clean",
        "procurement_category_clean",
        "procurement_method_clean",
    ]
    frequencies = {
        col: df[col].value_counts().to_dict() for col in freq_cols if col in df.columns
    }
    frequencies["top_10_countries"] = df["country_name_clean"].value_counts().head(10).to_dict()
    frequencies["top_10_primary_sectors"] = df["primary_sector"].value_counts().head(10).to_dict()

    tests: list[dict[str, Any]] = [
        run_chi_square_test(
            df,
            "region_clean",
            "notice_type_clean",
            hypothesis="H0: Notice type distribution is independent of World Bank region.",
            rationale="Both variables are nominal categoricals with sufficient sample counts.",
        ),
        run_chi_square_test(
            df,
            "procurement_category_clean",
            "procurement_method_clean",
            hypothesis="H0: Procurement method selection is independent of procurement category.",
            rationale="Both variables are nominal categoricals representing procurement structure.",
        ),
    ]

    groups = []
    group_names = []
    for nt, grp in df[df["deadline_duration_days"].notna() & (df["deadline_duration_days"] >= 0)].groupby("notice_type_clean"):
        if len(grp) >= 10:
            groups.append(grp["deadline_duration_days"].to_numpy(dtype=float))
            group_names.append(str(nt))

    if len(groups) >= 2:
        h_stat, kw_p = _kruskal_wallis_test(groups)
        tests.append(
            {
                "test": "Kruskal-Wallis H-Test (deadline_duration_days across notice_type_clean)",
                "executed": True,
                "hypothesis": "H0: The distribution of valid publication-to-deadline durations is identical across notice types.",
                "suitability_rationale": "Non-parametric alternative to one-way ANOVA because deadline durations are right-skewed and bounded at zero.",
                "groups_compared": group_names,
                "h_statistic": round(float(h_stat), 4),
                "p_value": float(kw_p),
                "significant_at_alpha_0_05": bool(kw_p < 0.05),
                "limitations": "Tests differences in distributions/medians across groups within the current sample window; does not establish causal rules.",
            }
        )

    cal_var = descriptive["publication_calendar_year"].get("variance", 0.0)
    correlation_note = (
        "Correlation between publication_calendar_year and deadline_duration_days was not computed "
        "because publication_calendar_year has zero variance in this sample window."
        if cal_var == 0.0
        else "Valid numeric variance present."
    )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "record_count": int(len(df)),
        "descriptive_statistics": descriptive,
        "frequency_distributions": frequencies,
        "statistical_tests": tests,
        "correlation_analysis": {"note": correlation_note},
    }


def run_statistics_pipeline(
    input_path: Path = DEFAULT_CLEANED_INPUT,
    output_path: Path = DEFAULT_STATS_OUTPUT,
) -> dict[str, Any]:
    if not input_path.exists():
        raise FileNotFoundError(f"Cleaned dataset not found: {input_path}")
    df = pd.read_csv(input_path, encoding="utf-8", low_memory=False)
    summary = generate_statistical_summary(df)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logger.info("Statistical summary written to %s", output_path)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate V3.0 descriptive statistics and tests.")
    parser.add_argument("--input", type=Path, default=DEFAULT_CLEANED_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_STATS_OUTPUT)
    args = parser.parse_args()
    try:
        run_statistics_pipeline(input_path=args.input, output_path=args.output)
        return 0
    except Exception as exc:
        logger.error("Statistics generation failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
