"""FastAPI router for V3.0 EDA & V4.0 PostgreSQL Analytical Views."""

from fastapi import APIRouter, Query

from app.analytics.schemas import (
    AnalyticsOverviewResponse,
    CountryAnalyticsResponse,
    DeadlineAnalyticsResponse,
    ProcurementMethodAnalyticsResponse,
    RegionAnalyticsResponse,
    SectorAnalyticsResponse,
    SqlCountryListResponse,
    SqlFilterEcho,
    SqlMethodsResponse,
    SqlOverviewResponse,
    SqlProjectsResponse,
    SqlRegionListResponse,
    SqlSectorListResponse,
    SqlTrendsResponse,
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
from app.analytics.sql_queries import (
    get_sql_countries,
    get_sql_methods,
    get_sql_overview,
    get_sql_projects,
    get_sql_regions,
    get_sql_sectors,
    get_sql_trends,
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


# -----------------------------------------------------------------------------
# V4.0 Phase 2: PostgreSQL Analytical View Endpoints (/api/v1/analytics/sql/*)
# -----------------------------------------------------------------------------


@router.get("/sql/overview", response_model=SqlOverviewResponse, summary="SQL View: Procurement Overview")
def sql_overview(
    country: str | None = Query(default=None, max_length=128),
    region: str | None = Query(default=None, max_length=128),
    sector: str | None = Query(default=None, max_length=256),
    procurement_method: str | None = Query(default=None, max_length=128),
    notice_type: str | None = Query(default=None, max_length=128),
    publication_year: int | None = Query(default=None, ge=1990, le=2035),
) -> SqlOverviewResponse:
    """Query PostgreSQL vw_procurement_cleaned with optional parameterized filters."""
    return get_sql_overview(
        SqlFilterEcho(
            country=country,
            region=region,
            sector=sector,
            procurement_method=procurement_method,
            notice_type=notice_type,
            publication_year=publication_year,
        )
    )


@router.get("/sql/countries", response_model=SqlCountryListResponse, summary="SQL View: Country Rankings")
def sql_countries(
    limit: int = Query(default=15, ge=1, le=200),
    include_unspecified: bool = Query(default=False),
    region: str | None = Query(default=None, max_length=128),
    notice_type: str | None = Query(default=None, max_length=128),
    publication_year: int | None = Query(default=None, ge=1990, le=2035),
) -> SqlCountryListResponse:
    """Query PostgreSQL vw_country_summary (or filtered vw_procurement_cleaned)."""
    return get_sql_countries(
        limit=limit,
        include_unspecified=include_unspecified,
        filters=SqlFilterEcho(region=region, notice_type=notice_type, publication_year=publication_year),
    )


@router.get("/sql/sectors", response_model=SqlSectorListResponse, summary="SQL View: Sector Rankings")
def sql_sectors(
    limit: int = Query(default=15, ge=1, le=100),
    include_unspecified: bool = Query(default=False),
    country: str | None = Query(default=None, max_length=128),
    region: str | None = Query(default=None, max_length=128),
    procurement_method: str | None = Query(default=None, max_length=128),
    publication_year: int | None = Query(default=None, ge=1990, le=2035),
) -> SqlSectorListResponse:
    """Query PostgreSQL vw_sector_summary (or filtered vw_procurement_cleaned)."""
    return get_sql_sectors(
        limit=limit,
        include_unspecified=include_unspecified,
        filters=SqlFilterEcho(
            country=country,
            region=region,
            procurement_method=procurement_method,
            publication_year=publication_year,
        ),
    )


@router.get("/sql/regions", response_model=SqlRegionListResponse, summary="SQL View: Regional Summary")
def sql_regions(
    notice_type: str | None = Query(default=None, max_length=128),
    procurement_method: str | None = Query(default=None, max_length=128),
    publication_year: int | None = Query(default=None, ge=1990, le=2035),
) -> SqlRegionListResponse:
    """Query PostgreSQL vw_region_summary (or filtered vw_procurement_cleaned)."""
    return get_sql_regions(
        filters=SqlFilterEcho(
            notice_type=notice_type,
            procurement_method=procurement_method,
            publication_year=publication_year,
        )
    )


@router.get("/sql/methods", response_model=SqlMethodsResponse, summary="SQL View: Methods & Notice Types")
def sql_methods(
    country: str | None = Query(default=None, max_length=128),
    region: str | None = Query(default=None, max_length=128),
    sector: str | None = Query(default=None, max_length=256),
    notice_type: str | None = Query(default=None, max_length=128),
    publication_year: int | None = Query(default=None, ge=1990, le=2035),
) -> SqlMethodsResponse:
    """Query PostgreSQL vw_procurement_method_summary and vw_notice_type_summary."""
    return get_sql_methods(
        filters=SqlFilterEcho(
            country=country,
            region=region,
            sector=sector,
            notice_type=notice_type,
            publication_year=publication_year,
        )
    )


@router.get("/sql/trends", response_model=SqlTrendsResponse, summary="SQL View: Monthly Trends")
def sql_trends(
    country: str | None = Query(default=None, max_length=128),
    region: str | None = Query(default=None, max_length=128),
    sector: str | None = Query(default=None, max_length=256),
    publication_year: int | None = Query(default=None, ge=1990, le=2035),
) -> SqlTrendsResponse:
    """Query PostgreSQL vw_monthly_trends (or filtered vw_procurement_cleaned)."""
    return get_sql_trends(
        filters=SqlFilterEcho(
            country=country,
            region=region,
            sector=sector,
            publication_year=publication_year,
        )
    )


@router.get("/sql/projects", response_model=SqlProjectsResponse, summary="SQL View: Project Rankings")
def sql_projects(
    limit: int = Query(default=15, ge=1, le=200),
    country: str | None = Query(default=None, max_length=128),
    region: str | None = Query(default=None, max_length=128),
    sector: str | None = Query(default=None, max_length=256),
    publication_year: int | None = Query(default=None, ge=1990, le=2035),
) -> SqlProjectsResponse:
    """Query PostgreSQL vw_project_rankings (or filtered vw_procurement_cleaned)."""
    return get_sql_projects(
        limit=limit,
        filters=SqlFilterEcho(
            country=country,
            region=region,
            sector=sector,
            publication_year=publication_year,
        ),
    )
