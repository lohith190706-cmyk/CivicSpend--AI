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
