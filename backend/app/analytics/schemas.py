"""Pydantic response schemas for V3.0 EDA & Statistical Analytics endpoints."""

from typing import Any

from pydantic import BaseModel


class CountItem(BaseModel):
    """Generic label-count pair for categorical aggregations."""

    label: str
    count: int


class AnalyticsOverviewResponse(BaseModel):
    """Response for GET /api/v1/analytics/overview."""

    data_source: str
    database_connected: bool
    total_notices: int
    unique_projects: int
    countries_represented: int
    regions_represented: int
    primary_sectors_represented: int
    notice_types_count: int
    procurement_methods_count: int
    min_publication_date: str | None = None
    max_publication_date: str | None = None
    descriptive_statistics: dict[str, Any] = {}
    statistical_tests: list[dict[str, Any]] = []


class CountryAnalyticsResponse(BaseModel):
    """Response for GET /api/v1/analytics/countries."""

    data_source: str
    total_countries: int
    top_countries: list[CountItem]
    lowest_countries: list[CountItem]


class RegionAnalyticsResponse(BaseModel):
    """Response for GET /api/v1/analytics/regions."""

    data_source: str
    regions: list[CountItem]
    region_by_notice_type: dict[str, dict[str, int]] = {}


class SectorAnalyticsResponse(BaseModel):
    """Response for GET /api/v1/analytics/sectors."""

    data_source: str
    total_primary_sectors: int
    top_sectors: list[CountItem]


class ProcurementMethodAnalyticsResponse(BaseModel):
    """Response for GET /api/v1/analytics/procurement-methods."""

    data_source: str
    methods: list[CountItem]
    notice_types: list[CountItem]
    method_by_category: dict[str, dict[str, int]] = {}


class TrendAnalyticsResponse(BaseModel):
    """Response for GET /api/v1/analytics/trends."""

    data_source: str
    min_publication_date: str | None = None
    max_publication_date: str | None = None
    daily_counts: list[CountItem]
    monthly_counts: list[CountItem]
    quarterly_counts: list[CountItem]
    yearly_counts: list[CountItem]


class DeadlineAnalyticsResponse(BaseModel):
    """Response for GET /api/v1/analytics/deadlines."""

    data_source: str
    valid_count: int
    invalid_negative_count: int
    missing_deadline_count: int
    mean_days: float | None = None
    median_days: float | None = None
    min_days: int | None = None
    max_days: int | None = None
    q1_days: float | None = None
    q3_days: float | None = None
    iqr_days: float | None = None


class SqlFilterEcho(BaseModel):
    """Echoes applied query filters for transparency."""

    country: str | None = None
    region: str | None = None
    sector: str | None = None
    procurement_method: str | None = None
    notice_type: str | None = None
    publication_year: int | None = None


class SqlOverviewResponse(BaseModel):
    """Response for GET /api/v1/analytics/sql/overview."""

    data_source: str = "postgresql_views"
    filters: SqlFilterEcho
    total_notices: int
    unique_projects: int
    unique_countries: int
    unique_regions: int
    unique_primary_sectors: int
    notice_types_count: int
    procurement_methods_count: int
    min_publication_date: str | None = None
    max_publication_date: str | None = None
    avg_valid_deadline_days: float | None = None
    negative_deadline_count: int = 0


class SqlRankedItem(BaseModel):
    """Generic ranked aggregate row from SQL views."""

    name: str
    notice_count: int
    unique_projects: int | None = None
    pct_of_total: float | None = None
    rank: int | None = None


class SqlCountryListResponse(BaseModel):
    """Response for GET /api/v1/analytics/sql/countries."""

    data_source: str = "postgresql_views"
    filters: SqlFilterEcho
    total_items: int
    items: list[SqlRankedItem]


class SqlSectorListResponse(BaseModel):
    """Response for GET /api/v1/analytics/sql/sectors."""

    data_source: str = "postgresql_views"
    filters: SqlFilterEcho
    total_items: int
    items: list[SqlRankedItem]


class SqlRegionItem(BaseModel):
    """Regional aggregate row."""

    region: str
    notice_count: int
    unique_projects: int
    distinct_countries: int
    pct_of_total: float
    rank: int


class SqlRegionListResponse(BaseModel):
    """Response for GET /api/v1/analytics/sql/regions."""

    data_source: str = "postgresql_views"
    filters: SqlFilterEcho
    items: list[SqlRegionItem]


class SqlMethodItem(BaseModel):
    """Procurement method breakdown row."""

    procurement_method: str
    notice_count: int
    pct_of_total: float
    contract_award_count: int
    ifb_count: int
    reoi_count: int


class SqlNoticeTypeItem(BaseModel):
    """Notice-type breakdown row with deadline stats."""

    notice_type: str
    notice_count: int
    pct_of_total: float
    avg_valid_deadline_days: float | None = None
    median_valid_deadline_days: float | None = None
    max_valid_deadline_days: int | None = None


class SqlMethodsResponse(BaseModel):
    """Response for GET /api/v1/analytics/sql/methods."""

    data_source: str = "postgresql_views"
    filters: SqlFilterEcho
    methods: list[SqlMethodItem]
    notice_types: list[SqlNoticeTypeItem]


class SqlTrendItem(BaseModel):
    """Monthly trend row."""

    publication_month: str
    publication_calendar_year: int | None = None
    notice_count: int
    unique_projects: int
    running_total_notices: int


class SqlTrendsResponse(BaseModel):
    """Response for GET /api/v1/analytics/sql/trends."""

    data_source: str = "postgresql_views"
    filters: SqlFilterEcho
    items: list[SqlTrendItem]


class SqlProjectItem(BaseModel):
    """Project ranking row."""

    project_id: str
    project_name: str | None = None
    country_name: str | None = None
    region: str | None = None
    primary_sector: str | None = None
    notice_count: int
    distinct_notice_types: int
    project_rank: int


class SqlProjectsResponse(BaseModel):
    """Response for GET /api/v1/analytics/sql/projects."""

    data_source: str = "postgresql_views"
    filters: SqlFilterEcho
    total_items: int
    items: list[SqlProjectItem]
