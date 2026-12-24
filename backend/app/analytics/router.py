"""FastAPI router for V3.0 Exploratory Data Analysis & Statistical Analytics."""

from fastapi import APIRouter, Query

from app.analytics.schemas import (
    AnalyticsOverviewResponse,
    CountryAnalyticsResponse,
    DeadlineAnalyticsResponse,
    ProcurementMethodAnalyticsResponse,
    RegionAnalyticsResponse,
    SectorAnalyticsResponse,
    TrendAnalyticsResponse,
)
from app.analytics.service import (
    get_analytics_overview,
    get_country_analytics,
    get_deadline_analytics,
    get_procurement_method_analytics,
    get_region_analytics,
    get_sector_analytics,
    get_trend_analytics,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", response_model=AnalyticsOverviewResponse, summary="EDA & Statistical Overview")
def analytics_overview() -> AnalyticsOverviewResponse:
    """Return high-level dataset counts, descriptive statistics, and statistical tests."""
    return get_analytics_overview()


@router.get("/countries", response_model=CountryAnalyticsResponse, summary="Country Distribution")
def analytics_countries(
    limit: int = Query(default=15, ge=1, le=150),
    include_unspecified: bool = Query(default=False),
) -> CountryAnalyticsResponse:
    """Return top and lowest countries by procurement notice count."""
    return get_country_analytics(limit=limit, include_unspecified=include_unspecified)


@router.get("/regions", response_model=RegionAnalyticsResponse, summary="Regional Distribution")
def analytics_regions() -> RegionAnalyticsResponse:
    """Return procurement notice counts by World Bank region and notice type."""
    return get_region_analytics()


@router.get("/sectors", response_model=SectorAnalyticsResponse, summary="Sector Distribution")
def analytics_sectors(
    limit: int = Query(default=15, ge=1, le=100),
    include_unspecified: bool = Query(default=False),
) -> SectorAnalyticsResponse:
    """Return top primary sectors by procurement notice count."""
    return get_sector_analytics(limit=limit, include_unspecified=include_unspecified)


@router.get(
    "/procurement-methods",
    response_model=ProcurementMethodAnalyticsResponse,
    summary="Procurement Method & Notice Type Analysis",
)
def analytics_procurement_methods() -> ProcurementMethodAnalyticsResponse:
    """Return procurement method, notice type, and category cross-tabulations."""
    return get_procurement_method_analytics()


@router.get("/trends", response_model=TrendAnalyticsResponse, summary="Publication Time-Series Trends")
def analytics_trends() -> TrendAnalyticsResponse:
    """Return daily, monthly, quarterly, and yearly publication trends."""
    return get_trend_analytics()


@router.get("/deadlines", response_model=DeadlineAnalyticsResponse, summary="Deadline Duration Analysis")
def analytics_deadlines() -> DeadlineAnalyticsResponse:
    """Return publication-to-deadline duration statistics and invalid date counts."""
    return get_deadline_analytics()
