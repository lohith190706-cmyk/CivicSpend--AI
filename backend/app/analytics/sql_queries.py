"""PostgreSQL analytical view query service for V4.0 Phase 2.

Queries PostgreSQL analytical views (vw_procurement_cleaned, vw_country_summary,
vw_sector_summary, vw_region_summary, vw_procurement_method_summary,
vw_notice_type_summary, vw_monthly_trends, vw_project_rankings) using
parameterized SQLAlchemy queries. Never falls back silently to CSV.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.analytics.schemas import (
    SqlCountryListResponse,
    SqlFilterEcho,
    SqlMethodItem,
    SqlMethodsResponse,
    SqlNoticeTypeItem,
    SqlOverviewResponse,
    SqlProjectItem,
    SqlProjectsResponse,
    SqlRankedItem,
    SqlRegionItem,
    SqlRegionListResponse,
    SqlSectorListResponse,
    SqlTrendItem,
    SqlTrendsResponse,
)
from app.database.session import SessionLocal, check_database_health

logger = logging.getLogger(__name__)


def _require_postgresql() -> Session:
    """Verify PostgreSQL connectivity and return an open Session (no CSV fallback)."""
    health = check_database_health()
    if not health.get("connected"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="PostgreSQL database is unreachable. SQL analytics require an active PostgreSQL connection.",
        )
    return SessionLocal()


def _build_where_clause(filters: SqlFilterEcho) -> tuple[str, dict[str, Any]]:
    """Build a parameterized WHERE clause over fixed, allowlisted view columns."""
    clauses: list[str] = ["1=1"]
    params: dict[str, Any] = {}

    if filters.country:
        clauses.append("LOWER(country_name_clean) = LOWER(:country)")
        params["country"] = filters.country.strip()
    if filters.region:
        clauses.append("LOWER(region_clean) = LOWER(:region)")
        params["region"] = filters.region.strip()
    if filters.sector:
        clauses.append("LOWER(primary_sector) = LOWER(:sector)")
        params["sector"] = filters.sector.strip()
    if filters.procurement_method:
        clauses.append("LOWER(procurement_method_clean) = LOWER(:procurement_method)")
        params["procurement_method"] = filters.procurement_method.strip()
    if filters.notice_type:
        clauses.append("LOWER(notice_type_clean) = LOWER(:notice_type)")
        params["notice_type"] = filters.notice_type.strip()
    if filters.publication_year is not None:
        clauses.append("publication_calendar_year = :publication_year")
        params["publication_year"] = filters.publication_year

    return " AND ".join(clauses), params


def _has_any_filter(filters: SqlFilterEcho) -> bool:
    return any(
        [
            filters.country,
            filters.region,
            filters.sector,
            filters.procurement_method,
            filters.notice_type,
            filters.publication_year is not None,
        ]
    )


def get_sql_overview(filters: SqlFilterEcho) -> SqlOverviewResponse:
    """Return overall procurement metrics from vw_procurement_cleaned."""
    where_sql, params = _build_where_clause(filters)
    sql = text(
        f"""
        SELECT
            COUNT(*) AS total_notices,
            COUNT(DISTINCT project_id) AS unique_projects,
            COUNT(DISTINCT country_name_clean) FILTER (WHERE country_name_clean <> 'Unspecified') AS unique_countries,
            COUNT(DISTINCT region_clean) FILTER (WHERE region_clean <> 'Unspecified') AS unique_regions,
            COUNT(DISTINCT primary_sector) FILTER (WHERE primary_sector <> 'Unspecified') AS unique_primary_sectors,
            COUNT(DISTINCT notice_type_clean) FILTER (WHERE notice_type_clean <> 'Unspecified') AS notice_types_count,
            COUNT(DISTINCT procurement_method_clean) FILTER (WHERE procurement_method_clean <> 'Unspecified') AS procurement_methods_count,
            MIN(publication_date) AS min_publication_date,
            MAX(publication_date) AS max_publication_date,
            ROUND(AVG(deadline_duration_days) FILTER (WHERE deadline_duration_days >= 0), 2) AS avg_valid_deadline_days,
            COUNT(*) FILTER (WHERE deadline_duration_days < 0) AS negative_deadline_count
        FROM vw_procurement_cleaned
        WHERE {where_sql}
        """
    )
    session = _require_postgresql()
    try:
        row = session.execute(sql, params).mappings().one()
        return SqlOverviewResponse(
            filters=filters,
            total_notices=int(row["total_notices"] or 0),
            unique_projects=int(row["unique_projects"] or 0),
            unique_countries=int(row["unique_countries"] or 0),
            unique_regions=int(row["unique_regions"] or 0),
            unique_primary_sectors=int(row["unique_primary_sectors"] or 0),
            notice_types_count=int(row["notice_types_count"] or 0),
            procurement_methods_count=int(row["procurement_methods_count"] or 0),
            min_publication_date=row["min_publication_date"].isoformat() if row["min_publication_date"] else None,
            max_publication_date=row["max_publication_date"].isoformat() if row["max_publication_date"] else None,
            avg_valid_deadline_days=float(row["avg_valid_deadline_days"]) if row["avg_valid_deadline_days"] is not None else None,
            negative_deadline_count=int(row["negative_deadline_count"] or 0),
        )
    except SQLAlchemyError as exc:
        logger.error("SQL overview query failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Database query execution failed.") from exc
    finally:
        session.close()


def get_sql_countries(
    limit: int = 15,
    include_unspecified: bool = False,
    filters: SqlFilterEcho | None = None,
) -> SqlCountryListResponse:
    """Return country rankings from vw_country_summary or filtered vw_procurement_cleaned."""
    flt = filters or SqlFilterEcho()
    session = _require_postgresql()
    try:
        if not _has_any_filter(flt):
            unspec_sql = "" if include_unspecified else "WHERE country_name_clean <> 'Unspecified'"
            sql = text(
                f"""
                SELECT country_name_clean AS name, notice_count, unique_projects, pct_of_total, country_rank AS rank
                FROM vw_country_summary
                {unspec_sql}
                ORDER BY notice_count DESC, country_name_clean ASC
                LIMIT :limit
                """
            )
            rows = session.execute(sql, {"limit": limit}).mappings().all()
        else:
            where_sql, params = _build_where_clause(flt)
            if not include_unspecified:
                where_sql += " AND country_name_clean <> 'Unspecified'"
            params["limit"] = limit
            sql = text(
                f"""
                SELECT
                    country_name_clean AS name,
                    COUNT(*) AS notice_count,
                    COUNT(DISTINCT project_id) AS unique_projects,
                    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS pct_of_total,
                    DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS rank
                FROM vw_procurement_cleaned
                WHERE {where_sql}
                GROUP BY country_name_clean
                ORDER BY notice_count DESC, country_name_clean ASC
                LIMIT :limit
                """
            )
            rows = session.execute(sql, params).mappings().all()

        items = [
            SqlRankedItem(
                name=str(r["name"]),
                notice_count=int(r["notice_count"]),
                unique_projects=int(r["unique_projects"]),
                pct_of_total=float(r["pct_of_total"] or 0.0),
                rank=int(r["rank"]),
            )
            for r in rows
        ]
        return SqlCountryListResponse(filters=flt, total_items=len(items), items=items)
    except SQLAlchemyError as exc:
        logger.error("SQL countries query failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Database query execution failed.") from exc
    finally:
        session.close()


def get_sql_sectors(
    limit: int = 15,
    include_unspecified: bool = False,
    filters: SqlFilterEcho | None = None,
) -> SqlSectorListResponse:
    """Return sector rankings from vw_sector_summary or filtered vw_procurement_cleaned."""
    flt = filters or SqlFilterEcho()
    session = _require_postgresql()
    try:
        if not _has_any_filter(flt):
            unspec_sql = "" if include_unspecified else "WHERE primary_sector <> 'Unspecified'"
            sql = text(
                f"""
                SELECT primary_sector AS name, notice_count, unique_projects, pct_of_total, sector_rank AS rank
                FROM vw_sector_summary
                {unspec_sql}
                ORDER BY notice_count DESC, primary_sector ASC
                LIMIT :limit
                """
            )
            rows = session.execute(sql, {"limit": limit}).mappings().all()
        else:
            where_sql, params = _build_where_clause(flt)
            if not include_unspecified:
                where_sql += " AND primary_sector <> 'Unspecified'"
            params["limit"] = limit
            sql = text(
                f"""
                SELECT
                    primary_sector AS name,
                    COUNT(*) AS notice_count,
                    COUNT(DISTINCT project_id) AS unique_projects,
                    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS pct_of_total,
                    DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS rank
                FROM vw_procurement_cleaned
                WHERE {where_sql}
                GROUP BY primary_sector
                ORDER BY notice_count DESC, primary_sector ASC
                LIMIT :limit
                """
            )
            rows = session.execute(sql, params).mappings().all()

        items = [
            SqlRankedItem(
                name=str(r["name"]),
                notice_count=int(r["notice_count"]),
                unique_projects=int(r["unique_projects"]),
                pct_of_total=float(r["pct_of_total"] or 0.0),
                rank=int(r["rank"]),
            )
            for r in rows
        ]
        return SqlSectorListResponse(filters=flt, total_items=len(items), items=items)
    except SQLAlchemyError as exc:
        logger.error("SQL sectors query failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Database query execution failed.") from exc
    finally:
        session.close()


def get_sql_regions(filters: SqlFilterEcho | None = None) -> SqlRegionListResponse:
    """Return regional comparisons from vw_region_summary or filtered vw_procurement_cleaned."""
    flt = filters or SqlFilterEcho()
    session = _require_postgresql()
    try:
        if not _has_any_filter(flt):
            sql = text(
                """
                SELECT region_clean AS region, notice_count, unique_projects, distinct_countries, pct_of_total, region_rank AS rank
                FROM vw_region_summary
                ORDER BY notice_count DESC, region_clean ASC
                """
            )
            rows = session.execute(sql).mappings().all()
        else:
            where_sql, params = _build_where_clause(flt)
            sql = text(
                f"""
                SELECT
                    region_clean AS region,
                    COUNT(*) AS notice_count,
                    COUNT(DISTINCT project_id) AS unique_projects,
                    COUNT(DISTINCT country_name_clean) FILTER (WHERE country_name_clean <> 'Unspecified') AS distinct_countries,
                    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS pct_of_total,
                    DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS rank
                FROM vw_procurement_cleaned
                WHERE {where_sql}
                GROUP BY region_clean
                ORDER BY notice_count DESC, region_clean ASC
                """
            )
            rows = session.execute(sql, params).mappings().all()

        items = [
            SqlRegionItem(
                region=str(r["region"]),
                notice_count=int(r["notice_count"]),
                unique_projects=int(r["unique_projects"]),
                distinct_countries=int(r["distinct_countries"]),
                pct_of_total=float(r["pct_of_total"] or 0.0),
                rank=int(r["rank"]),
            )
            for r in rows
        ]
        return SqlRegionListResponse(filters=flt, items=items)
    except SQLAlchemyError as exc:
        logger.error("SQL regions query failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Database query execution failed.") from exc
    finally:
        session.close()


def get_sql_methods(filters: SqlFilterEcho | None = None) -> SqlMethodsResponse:
    """Return procurement method and notice-type distributions."""
    flt = filters or SqlFilterEcho()
    session = _require_postgresql()
    try:
        if not _has_any_filter(flt):
            m_rows = session.execute(
                text(
                    """
                    SELECT procurement_method_clean AS procurement_method, notice_count, pct_of_total,
                           contract_award_count, ifb_count, reoi_count
                    FROM vw_procurement_method_summary
                    ORDER BY notice_count DESC, procurement_method_clean ASC
                    """
                )
            ).mappings().all()
            n_rows = session.execute(
                text(
                    """
                    SELECT notice_type_clean AS notice_type, notice_count, pct_of_total,
                           avg_valid_deadline_days, median_valid_deadline_days, max_valid_deadline_days
                    FROM vw_notice_type_summary
                    ORDER BY notice_count DESC, notice_type_clean ASC
                    """
                )
            ).mappings().all()
        else:
            where_sql, params = _build_where_clause(flt)
            m_rows = session.execute(
                text(
                    f"""
                    SELECT
                        procurement_method_clean AS procurement_method,
                        COUNT(*) AS notice_count,
                        ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS pct_of_total,
                        SUM(CASE WHEN notice_type_clean = 'Contract Award' THEN 1 ELSE 0 END) AS contract_award_count,
                        SUM(CASE WHEN notice_type_clean = 'Invitation for Bids' THEN 1 ELSE 0 END) AS ifb_count,
                        SUM(CASE WHEN notice_type_clean = 'Request for Expression of Interest' THEN 1 ELSE 0 END) AS reoi_count
                    FROM vw_procurement_cleaned
                    WHERE {where_sql}
                    GROUP BY procurement_method_clean
                    ORDER BY notice_count DESC, procurement_method_clean ASC
                    """
                ),
                params,
            ).mappings().all()
            n_rows = session.execute(
                text(
                    f"""
                    SELECT
                        notice_type_clean AS notice_type,
                        COUNT(*) AS notice_count,
                        ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS pct_of_total,
                        ROUND(AVG(deadline_duration_days) FILTER (WHERE deadline_duration_days >= 0), 2) AS avg_valid_deadline_days,
                        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY deadline_duration_days)
                            FILTER (WHERE deadline_duration_days >= 0) AS median_valid_deadline_days,
                        MAX(deadline_duration_days) FILTER (WHERE deadline_duration_days >= 0) AS max_valid_deadline_days
                    FROM vw_procurement_cleaned
                    WHERE {where_sql}
                    GROUP BY notice_type_clean
                    ORDER BY notice_count DESC, notice_type_clean ASC
                    """
                ),
                params,
            ).mappings().all()

        methods = [
            SqlMethodItem(
                procurement_method=str(r["procurement_method"]),
                notice_count=int(r["notice_count"]),
                pct_of_total=float(r["pct_of_total"] or 0.0),
                contract_award_count=int(r["contract_award_count"] or 0),
                ifb_count=int(r["ifb_count"] or 0),
                reoi_count=int(r["reoi_count"] or 0),
            )
            for r in m_rows
        ]
        notice_types = [
            SqlNoticeTypeItem(
                notice_type=str(r["notice_type"]),
                notice_count=int(r["notice_count"]),
                pct_of_total=float(r["pct_of_total"] or 0.0),
                avg_valid_deadline_days=float(r["avg_valid_deadline_days"]) if r["avg_valid_deadline_days"] is not None else None,
                median_valid_deadline_days=float(r["median_valid_deadline_days"]) if r["median_valid_deadline_days"] is not None else None,
                max_valid_deadline_days=int(r["max_valid_deadline_days"]) if r["max_valid_deadline_days"] is not None else None,
            )
            for r in n_rows
        ]
        return SqlMethodsResponse(filters=flt, methods=methods, notice_types=notice_types)
    except SQLAlchemyError as exc:
        logger.error("SQL methods query failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Database query execution failed.") from exc
    finally:
        session.close()


def get_sql_trends(filters: SqlFilterEcho | None = None) -> SqlTrendsResponse:
    """Return monthly publication trends with running totals."""
    flt = filters or SqlFilterEcho()
    session = _require_postgresql()
    try:
        if not _has_any_filter(flt):
            sql = text(
                """
                SELECT publication_month, publication_calendar_year, notice_count, unique_projects, running_total_notices
                FROM vw_monthly_trends
                ORDER BY publication_month ASC
                """
            )
            rows = session.execute(sql).mappings().all()
        else:
            where_sql, params = _build_where_clause(flt)
            sql = text(
                f"""
                SELECT
                    publication_month,
                    publication_calendar_year,
                    COUNT(*) AS notice_count,
                    COUNT(DISTINCT project_id) AS unique_projects,
                    SUM(COUNT(*)) OVER (ORDER BY publication_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total_notices
                FROM vw_procurement_cleaned
                WHERE {where_sql} AND publication_month IS NOT NULL
                GROUP BY publication_month, publication_calendar_year
                ORDER BY publication_month ASC
                """
            )
            rows = session.execute(sql, params).mappings().all()

        items = [
            SqlTrendItem(
                publication_month=str(r["publication_month"]),
                publication_calendar_year=int(r["publication_calendar_year"]) if r["publication_calendar_year"] is not None else None,
                notice_count=int(r["notice_count"]),
                unique_projects=int(r["unique_projects"]),
                running_total_notices=int(r["running_total_notices"]),
            )
            for r in rows
        ]
        return SqlTrendsResponse(filters=flt, items=items)
    except SQLAlchemyError as exc:
        logger.error("SQL trends query failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Database query execution failed.") from exc
    finally:
        session.close()


def get_sql_projects(
    limit: int = 15,
    filters: SqlFilterEcho | None = None,
) -> SqlProjectsResponse:
    """Return top ranked World Bank projects by notice count."""
    flt = filters or SqlFilterEcho()
    session = _require_postgresql()
    try:
        if not _has_any_filter(flt):
            sql = text(
                """
                SELECT project_id, project_name, country_name_clean AS country_name, region_clean AS region,
                       primary_sector, notice_count, distinct_notice_types, project_rank
                FROM vw_project_rankings
                ORDER BY notice_count DESC, project_id ASC
                LIMIT :limit
                """
            )
            rows = session.execute(sql, {"limit": limit}).mappings().all()
        else:
            where_sql, params = _build_where_clause(flt)
            params["limit"] = limit
            sql = text(
                f"""
                SELECT
                    project_id,
                    MAX(project_name_clean) AS project_name,
                    MAX(country_name_clean) AS country_name,
                    MAX(region_clean) AS region,
                    MAX(primary_sector) AS primary_sector,
                    COUNT(*) AS notice_count,
                    COUNT(DISTINCT notice_type_clean) AS distinct_notice_types,
                    DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS project_rank
                FROM vw_procurement_cleaned
                WHERE {where_sql} AND project_id IS NOT NULL
                GROUP BY project_id
                ORDER BY notice_count DESC, project_id ASC
                LIMIT :limit
                """
            )
            rows = session.execute(sql, params).mappings().all()

        items = [
            SqlProjectItem(
                project_id=str(r["project_id"]),
                project_name=r["project_name"],
                country_name=r["country_name"],
                region=r["region"],
                primary_sector=r["primary_sector"],
                notice_count=int(r["notice_count"]),
                distinct_notice_types=int(r["distinct_notice_types"]),
                project_rank=int(r["project_rank"]),
            )
            for r in rows
        ]
        return SqlProjectsResponse(filters=flt, total_items=len(items), items=items)
    except SQLAlchemyError as exc:
        logger.error("SQL projects query failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Database query execution failed.") from exc
    finally:
        session.close()
