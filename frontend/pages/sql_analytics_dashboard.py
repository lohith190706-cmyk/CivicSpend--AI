"""V4.0 Phase 3: Interactive SQL BI Dashboard & SQL Explorer page."""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.styles import render_hero
from utils.api_client import DEFAULT_API_BASE_URL, fetch_backend_endpoint
from utils.sql_explorer_catalog import SQL_EXPLORER_CATALOG

render_hero(
    title="SQL BI Dashboard & Explorer",
    subtitle="Interactive Business Intelligence powered by PostgreSQL analytical views (V4.0) and a curated SQL Explorer.",
    badge="VERSION 4.0 POSTGRESQL ANALYTICS",
)


@st.cache_data(ttl=120, show_spinner=False)
def cached_sql_get(path: str, query_params: tuple[tuple[str, str], ...]) -> dict[str, Any]:
    """Fetch a V4.0 SQL analytics endpoint with short-lived caching (120s)."""
    if query_params:
        qs = "&".join(f"{k}={v}" for k, v in query_params)
        full_path = f"{path}?{qs}"
    else:
        full_path = path
    return fetch_backend_endpoint(full_path, base_url=DEFAULT_API_BASE_URL, timeout=10.0)


def build_query_params(filters: dict[str, Any]) -> tuple[tuple[str, str], ...]:
    """Convert non-empty filter selections into a sorted hashable tuple for caching."""
    from urllib.parse import quote_plus

    pairs: list[tuple[str, str]] = []
    for key in sorted(filters.keys()):
        val = filters[key]
        if val is not None and str(val).strip() != "" and str(val) != "All":
            pairs.append((key, quote_plus(str(val).strip())))
    return tuple(pairs)


tab_bi, tab_explorer = st.tabs(["Interactive SQL BI Dashboard", "SQL Explorer (Learning Mode)"])

with tab_bi:
    # Load unfiltered option lists once (cached 120s) for sidebar dropdowns
    opt_countries = cached_sql_get("/api/v1/analytics/sql/countries", (("limit", "150"),))
    opt_regions = cached_sql_get("/api/v1/analytics/sql/regions", ())
    opt_sectors = cached_sql_get("/api/v1/analytics/sql/sectors", (("limit", "100"),))
    opt_methods = cached_sql_get("/api/v1/analytics/sql/methods", ())

    if not opt_countries["ok"]:
        st.error(f"SQL Analytics API unavailable: {opt_countries.get('error')}")
        st.info(
            "Ensure the FastAPI backend (`uvicorn app.main:app` in `backend/`) and PostgreSQL 17 (`civicspend`) are running."
        )
    else:
        with st.sidebar:
            st.subheader("SQL BI Filters")
            country_choices = ["All"] + [i["name"] for i in opt_countries["data"].get("items", [])]
            region_choices = ["All"] + [i["region"] for i in opt_regions["data"].get("items", [])] if opt_regions["ok"] else ["All"]
            sector_choices = ["All"] + [i["name"] for i in opt_sectors["data"].get("items", [])] if opt_sectors["ok"] else ["All"]
            method_choices = ["All"] + [i["procurement_method"] for i in opt_methods["data"].get("methods", [])] if opt_methods["ok"] else ["All"]
            notice_choices = ["All"] + [i["notice_type"] for i in opt_methods["data"].get("notice_types", [])] if opt_methods["ok"] else ["All"]

            sel_country = st.selectbox("Country", country_choices)
            sel_region = st.selectbox("Region", region_choices)
            sel_sector = st.selectbox("Primary Sector", sector_choices)
            sel_method = st.selectbox("Procurement Method", method_choices)
            sel_notice = st.selectbox("Notice Type", notice_choices)

        active_filters = {
            "country": sel_country,
            "region": sel_region,
            "sector": sel_sector,
            "procurement_method": sel_method,
            "notice_type": sel_notice,
        }
        q_params = build_query_params(active_filters)

        overview_res = cached_sql_get("/api/v1/analytics/sql/overview", q_params)
        if not overview_res["ok"]:
            st.error(f"Failed to load SQL overview: {overview_res.get('error')}")
        else:
            ov = overview_res["data"]
            st.info(
                f"**Data Source**: PostgreSQL Analytical Views (`{ov.get('data_source')}`) | "
                f"**Date Range**: `{ov.get('min_publication_date')}` to `{ov.get('max_publication_date')}` | "
                "**Note**: DS00979 contains procurement notices only (no monetary award amounts)."
            )

            if ov.get("total_notices", 0) == 0:
                st.warning("No procurement notices match the selected SQL filter combination.")
            else:
                # 1. Overview KPIs
                k1, k2, k3, k4, k5, k6, k7 = st.columns(7)
                k1.metric("Notices", f"{ov['total_notices']:,}")
                k2.metric("Projects", f"{ov['unique_projects']:,}")
                k3.metric("Countries", f"{ov['unique_countries']:,}")
                k4.metric("Regions", f"{ov['unique_regions']:,}")
                k5.metric("Sectors", f"{ov['unique_primary_sectors']:,}")
                k6.metric("Notice Types", f"{ov['notice_types_count']:,}")
                k7.metric("Methods", f"{ov['procurement_methods_count']:,}")

                st.divider()

                # 2. Country & 3. Sector Intelligence
                col_c, col_s = st.columns(2)
                c_params = build_query_params(
                    {"region": sel_region, "notice_type": sel_notice, "limit": "10"}
                )
                c_res = cached_sql_get("/api/v1/analytics/sql/countries", c_params)
                with col_c:
                    st.subheader("Top 10 Countries (SQL View)")
                    if c_res["ok"] and c_res["data"]["items"]:
                        c_df = pd.DataFrame(c_res["data"]["items"]).sort_values("notice_count")
                        fig_c = px.bar(
                            c_df,
                            x="notice_count",
                            y="name",
                            orientation="h",
                            text="notice_count",
                            color_discrete_sequence=["#1d4ed8"],
                            labels={"notice_count": "Notices", "name": "Country"},
                        )
                        fig_c.update_layout(height=380, margin=dict(l=10, r=10, t=20, b=10))
                        st.plotly_chart(fig_c, use_container_width=True)
                    else:
                        st.info("No country data for current filters.")

                s_params = build_query_params(
                    {"country": sel_country, "region": sel_region, "procurement_method": sel_method, "limit": "10"}
                )
                s_res = cached_sql_get("/api/v1/analytics/sql/sectors", s_params)
                with col_s:
                    st.subheader("Top 10 Primary Sectors (SQL View)")
                    if s_res["ok"] and s_res["data"]["items"]:
                        s_df = pd.DataFrame(s_res["data"]["items"]).sort_values("notice_count")
                        fig_s = px.bar(
                            s_df,
                            x="notice_count",
                            y="name",
                            orientation="h",
                            text="notice_count",
                            color_discrete_sequence=["#4338ca"],
                            labels={"notice_count": "Notices", "name": "Primary Sector"},
                        )
                        fig_s.update_layout(height=380, margin=dict(l=10, r=10, t=20, b=10))
                        st.plotly_chart(fig_s, use_container_width=True)
                    else:
                        st.info("No sector data for current filters.")

                # 4. Regional & 5. Method/Notice Intelligence
                col_r, col_m = st.columns(2)
                r_params = build_query_params({"notice_type": sel_notice, "procurement_method": sel_method})
                r_res = cached_sql_get("/api/v1/analytics/sql/regions", r_params)
                with col_r:
                    st.subheader("Regional Distribution (SQL View)")
                    if r_res["ok"] and r_res["data"]["items"]:
                        r_df = pd.DataFrame(r_res["data"]["items"]).sort_values("notice_count")
                        fig_r = px.bar(
                            r_df,
                            x="notice_count",
                            y="region",
                            orientation="h",
                            text="notice_count",
                            color_discrete_sequence=["#0f766e"],
                            labels={"notice_count": "Notices", "region": "World Bank Region"},
                        )
                        fig_r.update_layout(height=380, margin=dict(l=10, r=10, t=20, b=10))
                        st.plotly_chart(fig_r, use_container_width=True)
                    else:
                        st.info("No regional data for current filters.")

                m_params = build_query_params(
                    {"country": sel_country, "region": sel_region, "sector": sel_sector, "notice_type": sel_notice}
                )
                m_res = cached_sql_get("/api/v1/analytics/sql/methods", m_params)
                with col_m:
                    st.subheader("Procurement Methods (SQL View)")
                    if m_res["ok"] and m_res["data"]["methods"]:
                        m_df = pd.DataFrame(m_res["data"]["methods"]).sort_values("notice_count")
                        fig_m = px.bar(
                            m_df,
                            x="notice_count",
                            y="procurement_method",
                            orientation="h",
                            text="notice_count",
                            color_discrete_sequence=["#b45309"],
                            labels={"notice_count": "Notices", "procurement_method": "Method"},
                        )
                        fig_m.update_layout(height=380, margin=dict(l=10, r=10, t=20, b=10))
                        st.plotly_chart(fig_m, use_container_width=True)
                    else:
                        st.info("No procurement method data for current filters.")

                # 6. Trend Analysis & 7. Project Intelligence
                col_t, col_p = st.columns(2)
                t_params = build_query_params({"country": sel_country, "region": sel_region, "sector": sel_sector})
                t_res = cached_sql_get("/api/v1/analytics/sql/trends", t_params)
                with col_t:
                    st.subheader("Monthly Trends & Running Total")
                    if t_res["ok"] and t_res["data"]["items"]:
                        t_df = pd.DataFrame(t_res["data"]["items"])
                        fig_t = go.Figure()
                        fig_t.add_bar(
                            x=t_df["publication_month"],
                            y=t_df["notice_count"],
                            name="Monthly Notices",
                            marker_color="#2563eb",
                        )
                        fig_t.add_scatter(
                            x=t_df["publication_month"],
                            y=t_df["running_total_notices"],
                            name="Running Total",
                            mode="lines+markers",
                            marker_color="#dc2626",
                        )
                        fig_t.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10))
                        st.plotly_chart(fig_t, use_container_width=True)
                    else:
                        st.info("No trend data for current filters.")

                p_params = build_query_params(
                    {"country": sel_country, "region": sel_region, "sector": sel_sector, "limit": "10"}
                )
                p_res = cached_sql_get("/api/v1/analytics/sql/projects", p_params)
                with col_p:
                    st.subheader("Top 10 Active Projects (SQL View)")
                    if p_res["ok"] and p_res["data"]["items"]:
                        p_df = pd.DataFrame(p_res["data"]["items"])
                        st.dataframe(
                            p_df[["project_rank", "project_id", "country_name", "notice_count", "project_name"]],
                            use_container_width=True,
                            hide_index=True,
                        )
                    else:
                        st.info("No project data for current filters.")

with tab_explorer:
    st.subheader("Curated SQL Explorer (Read-Only Learning Reference)")
    st.caption(
        "Explore approved PostgreSQL queries powering CivicSpend AI V4.0. "
        "Arbitrary SQL execution is intentionally disabled for security."
    )

    selected_title = st.selectbox(
        "Select an Analytical Query",
        [entry["title"] for entry in SQL_EXPLORER_CATALOG],
    )
    entry = next(e for e in SQL_EXPLORER_CATALOG if e["title"] == selected_title)

    st.markdown(f"**Business Question**: {entry['business_question']}")
    st.markdown("**SQL Concepts Used**: " + ", ".join(f"`{c}`" for c in entry["concepts"]))
    st.code(entry["sql"], language="sql")
    st.markdown(f"**Expected Result Structure**: {entry['expected_structure']}")
    st.info(f"**Business Interpretation**: {entry['business_interpretation']}")
