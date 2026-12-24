"""Analytics service computing V3.0 EDA & statistical metrics from real data."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.analytics.schemas import (
    AnalyticsOverviewResponse,
    CountItem,
    CountryAnalyticsResponse,
    DeadlineAnalyticsResponse,
    ProcurementMethodAnalyticsResponse,
    RegionAnalyticsResponse,
    SectorAnalyticsResponse,
    TrendAnalyticsResponse,
)
from app.database.session import SessionLocal, check_database_health
from app.models.procurement import ProcurementStaging

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
CLEANED_CSV_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_procurement_data.csv"
STATS_JSON_PATH = PROJECT_ROOT / "data" / "processed" / "statistical_summary.json"

_REGION_NORMALIZATION = {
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


def _normalize_region(value: str | None) -> str:
    if not value or not value.strip():
        return "Unspecified"
    cleaned = " ".join(value.strip().split())
    return _REGION_NORMALIZATION.get(cleaned.lower(), cleaned)


def _load_analytics_dataframe() -> tuple[pd.DataFrame, str, bool]:
    """Load procurement records from PostgreSQL if connected & populated, else cleaned CSV."""
    db_health = check_database_health()
    db_connected = bool(db_health["connected"])

    if db_connected:
        session = SessionLocal()
        try:
            rows = session.scalars(select(ProcurementStaging)).all()
            if rows:
                records = [
                    {
                        "source_record_id": r.source_record_id,
                        "project_id": r.project_id,
                        "country_name_clean": r.country_name or "Unspecified",
                        "region_clean": _normalize_region(r.region),
                        "primary_sector": (r.sector.split(";")[0].strip() if r.sector else "Unspecified"),
                        "notice_type_clean": r.notice_type or "Unspecified",
                        "procurement_category_clean": r.procurement_category or "Unspecified",
                        "procurement_method_clean": r.procurement_method or "Unspecified",
                        "publication_date": r.publication_date.isoformat() if r.publication_date else None,
                        "deadline_date": r.deadline_date.isoformat() if r.deadline_date else None,
                        "publication_calendar_year": r.publication_calendar_year,
                    }
                    for r in rows
                ]
                df = pd.DataFrame(records)
                pub = pd.to_datetime(df["publication_date"], errors="coerce")
                dl = pd.to_datetime(df["deadline_date"], errors="coerce")
                df["publication_year_month"] = pub.dt.strftime("%Y-%m")
                df["publication_quarter"] = pub.dt.year.astype(str) + "-Q" + (((pub.dt.month - 1) // 3) + 1).astype(str)
                df["deadline_duration_days"] = (dl - pub).dt.days
                return df, "postgresql", True
        except SQLAlchemyError as exc:
            logger.warning("PostgreSQL analytics query failed (%s); falling back to processed CSV.", type(exc).__name__)
        finally:
            session.close()

    if not CLEANED_CSV_PATH.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cleaned procurement dataset not found. Run scripts/clean_data.py first.",
        )

    df = pd.read_csv(CLEANED_CSV_PATH, encoding="utf-8", low_memory=False)
    return df, "processed_csv", db_connected


def _series_to_count_items(series: pd.Series, limit: int | None = None) -> list[CountItem]:
    if limit is not None:
        series = series.head(limit)
    return [CountItem(label=str(idx), count=int(val)) for idx, val in series.items()]


def get_analytics_overview() -> AnalyticsOverviewResponse:
    df, source, db_connected = _load_analytics_dataframe()
    pub_dates = pd.to_datetime(df["publication_date"], errors="coerce").dropna()

    stats_data: dict[str, Any] = {}
    if STATS_JSON_PATH.exists():
        try:
            stats_data = json.loads(STATS_JSON_PATH.read_text(encoding="utf-8"))
        except Exception:
            stats_data = {}

    return AnalyticsOverviewResponse(
        data_source=source,
        database_connected=db_connected,
        total_notices=int(len(df)),
        unique_projects=int(df["project_id"].nunique(dropna=True)),
        countries_represented=int(df.loc[df["country_name_clean"] != "Unspecified", "country_name_clean"].nunique()),
        regions_represented=int(df.loc[df["region_clean"] != "Unspecified", "region_clean"].nunique()),
        primary_sectors_represented=int(df.loc[df["primary_sector"] != "Unspecified", "primary_sector"].nunique()),
        notice_types_count=int(df["notice_type_clean"].nunique()),
        procurement_methods_count=int(df.loc[df["procurement_method_clean"] != "Unspecified", "procurement_method_clean"].nunique()),
        min_publication_date=pub_dates.min().date().isoformat() if not pub_dates.empty else None,
        max_publication_date=pub_dates.max().date().isoformat() if not pub_dates.empty else None,
        descriptive_statistics=stats_data.get("descriptive_statistics", {}),
        statistical_tests=stats_data.get("statistical_tests", []),
    )


def get_country_analytics(limit: int = 15, include_unspecified: bool = False) -> CountryAnalyticsResponse:
    df, source, _ = _load_analytics_dataframe()
    subset = df if include_unspecified else df[df["country_name_clean"] != "Unspecified"]
    counts = subset["country_name_clean"].value_counts()
    return CountryAnalyticsResponse(
        data_source=source,
        total_countries=int(len(counts)),
        top_countries=_series_to_count_items(counts, limit=limit),
        lowest_countries=_series_to_count_items(counts.iloc[::-1], limit=min(10, len(counts))),
    )


def get_region_analytics() -> RegionAnalyticsResponse:
    df, source, _ = _load_analytics_dataframe()
    counts = df["region_clean"].value_counts()
    ct = pd.crosstab(df["region_clean"], df["notice_type_clean"])
    region_by_nt = {
        str(reg): {str(nt): int(val) for nt, val in row.items()}
        for reg, row in ct.iterrows()
    }
    return RegionAnalyticsResponse(
        data_source=source,
        regions=_series_to_count_items(counts),
        region_by_notice_type=region_by_nt,
    )


def get_sector_analytics(limit: int = 15, include_unspecified: bool = False) -> SectorAnalyticsResponse:
    df, source, _ = _load_analytics_dataframe()
    subset = df if include_unspecified else df[df["primary_sector"] != "Unspecified"]
    counts = subset["primary_sector"].value_counts()
    return SectorAnalyticsResponse(
        data_source=source,
        total_primary_sectors=int(len(counts)),
        top_sectors=_series_to_count_items(counts, limit=limit),
    )


def get_procurement_method_analytics() -> ProcurementMethodAnalyticsResponse:
    df, source, _ = _load_analytics_dataframe()
    method_counts = df["procurement_method_clean"].value_counts()
    notice_counts = df["notice_type_clean"].value_counts()
    ct = pd.crosstab(df["procurement_method_clean"], df["procurement_category_clean"])
    method_by_cat = {
        str(m): {str(cat): int(val) for cat, val in row.items()}
        for m, row in ct.iterrows()
    }
    return ProcurementMethodAnalyticsResponse(
        data_source=source,
        methods=_series_to_count_items(method_counts),
        notice_types=_series_to_count_items(notice_counts),
        method_by_category=method_by_cat,
    )


def get_trend_analytics() -> TrendAnalyticsResponse:
    df, source, _ = _load_analytics_dataframe()
    pub_dates = pd.to_datetime(df["publication_date"], errors="coerce").dropna()

    daily = df["publication_date"].dropna().value_counts().sort_index()
    monthly = df["publication_year_month"].dropna().value_counts().sort_index()
    quarterly = df["publication_quarter"].dropna().value_counts().sort_index()
    yearly = df["publication_calendar_year"].dropna().astype(int).astype(str).value_counts().sort_index()

    return TrendAnalyticsResponse(
        data_source=source,
        min_publication_date=pub_dates.min().date().isoformat() if not pub_dates.empty else None,
        max_publication_date=pub_dates.max().date().isoformat() if not pub_dates.empty else None,
        daily_counts=_series_to_count_items(daily),
        monthly_counts=_series_to_count_items(monthly),
        quarterly_counts=_series_to_count_items(quarterly),
        yearly_counts=_series_to_count_items(yearly),
    )


def get_deadline_analytics() -> DeadlineAnalyticsResponse:
    df, source, _ = _load_analytics_dataframe()
    dur = pd.to_numeric(df["deadline_duration_days"], errors="coerce")
    valid = dur[dur.notna() & (dur >= 0)]
    neg_count = int((dur.notna() & (dur < 0)).sum())
    missing_count = int(dur.isna().sum())

    q1 = round(float(np.percentile(valid, 25)), 2) if not valid.empty else None
    q3 = round(float(np.percentile(valid, 75)), 2) if not valid.empty else None

    return DeadlineAnalyticsResponse(
        data_source=source,
        valid_count=int(len(valid)),
        invalid_negative_count=neg_count,
        missing_deadline_count=missing_count,
        mean_days=round(float(valid.mean()), 2) if not valid.empty else None,
        median_days=round(float(valid.median()), 2) if not valid.empty else None,
        min_days=int(valid.min()) if not valid.empty else None,
        max_days=int(valid.max()) if not valid.empty else None,
        q1_days=q1,
        q3_days=q3,
        iqr_days=round(q3 - q1, 2) if q1 is not None and q3 is not None else None,
    )
