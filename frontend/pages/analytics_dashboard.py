"""Analytics Dashboard page for CivicSpend AI (V3.0 EDA & Statistical Intelligence)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from components.styles import render_hero

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

CLEANED_CSV = PROJECT_ROOT / "data" / "processed" / "cleaned_procurement_data.csv"
STATS_JSON = PROJECT_ROOT / "data" / "processed" / "statistical_summary.json"

render_hero(
    title="Analytics Dashboard",
    subtitle="Exploratory Data Analysis & Statistical Intelligence — World Bank Procurement Notices (DS00979).",
    badge="VERSION 3.0 EDA & STATISTICS",
)


@st.cache_data(ttl=60)
def load_analytics_data() -> tuple[pd.DataFrame, str]:
    """Load procurement data from PostgreSQL when available, else fallback to processed CSV."""
    try:
        from app.analytics.service import _load_analytics_dataframe

        df_loaded, source, _ = _load_analytics_dataframe()
        return df_loaded, source
    except Exception:
        if CLEANED_CSV.exists():
            return pd.read_csv(CLEANED_CSV, encoding="utf-8", low_memory=False), "processed_csv"
        return pd.DataFrame(), "unavailable"


df, active_source = load_analytics_data()
if df.empty:
    st.warning(
        "Procurement dataset is unavailable in PostgreSQL and `data/processed/cleaned_procurement_data.csv` was not found. "
        "Run `python scripts/clean_data.py` or `python scripts/ingest_data.py`."
    )
    st.stop()

min_date = df["publication_date"].dropna().min()
max_date = df["publication_date"].dropna().max()
source_label = "PostgreSQL (`procurement_staging`)" if active_source == "postgresql" else "Processed CSV (Fallback)"

st.info(
    f"**Data Source**: {source_label} | "
    f"**Dataset**: World Bank Procurement Notices (`DS00979`) | "
    f"**Publication Date Range**: `{min_date}` to `{max_date}` | "
    "**Note**: This dataset tracks procurement notices and does **not** contain monetary contract award amounts."
)

# B. Interactive Filters (Sidebar)
with st.sidebar:
    st.subheader("Analytics Filters")
    regions = sorted(df["region_clean"].dropna().unique().tolist())
    sel_regions = st.multiselect("Region", regions, default=[])

    countries = sorted(df["country_name_clean"].dropna().unique().tolist())
    sel_countries = st.multiselect("Country", countries, default=[])

    sectors = sorted(df["primary_sector"].dropna().unique().tolist())
    sel_sectors = st.multiselect("Primary Sector", sectors, default=[])

    methods = sorted(df["procurement_method_clean"].dropna().unique().tolist())
    sel_methods = st.multiselect("Procurement Method", methods, default=[])

    notice_types = sorted(df["notice_type_clean"].dropna().unique().tolist())
    sel_notices = st.multiselect("Notice Type", notice_types, default=[])

    years = sorted(df["publication_calendar_year"].dropna().astype(int).unique().tolist())
    sel_years = st.multiselect("Publication Year", years, default=[])

filtered = df.copy()
if sel_regions:
    filtered = filtered[filtered["region_clean"].isin(sel_regions)]
if sel_countries:
    filtered = filtered[filtered["country_name_clean"].isin(sel_countries)]
if sel_sectors:
    filtered = filtered[filtered["primary_sector"].isin(sel_sectors)]
if sel_methods:
    filtered = filtered[filtered["procurement_method_clean"].isin(sel_methods)]
if sel_notices:
    filtered = filtered[filtered["notice_type_clean"].isin(sel_notices)]
if sel_years:
    filtered = filtered[filtered["publication_calendar_year"].isin(sel_years)]

if filtered.empty:
    st.warning("No records match the current filter selection. Adjust sidebar filters to view analytics.")
    st.stop()

# A. KPI Cards (Notice & Structural Metrics Only — No Fabricated Spending KPIs)
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Procurement Notices", f"{len(filtered):,}")
k2.metric("Unique Projects", f"{filtered['project_id'].nunique():,}")
k3.metric(
    "Countries Represented",
    f"{filtered.loc[filtered['country_name_clean'] != 'Unspecified', 'country_name_clean'].nunique():,}",
)
k4.metric(
    "Regions Represented",
    f"{filtered.loc[filtered['region_clean'] != 'Unspecified', 'region_clean'].nunique():,}",
)
k5.metric(
    "Primary Sectors",
    f"{filtered.loc[filtered['primary_sector'] != 'Unspecified', 'primary_sector'].nunique():,}",
)

st.divider()

# C. Interactive Charts
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Top 15 Countries (Excluding Unspecified)")
    c_counts = (
        filtered.loc[filtered["country_name_clean"] != "Unspecified", "country_name_clean"]
        .value_counts()
        .head(15)
        .reset_index()
    )
    c_counts.columns = ["Country", "Notices"]
    fig_country = px.bar(
        c_counts.sort_values("Notices"),
        x="Notices",
        y="Country",
        orientation="h",
        color_discrete_sequence=["#1d4ed8"],
    )
    fig_country.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_country, use_container_width=True)

with col_right:
    st.subheader("Regional Distribution")
    r_counts = filtered["region_clean"].value_counts().reset_index()
    r_counts.columns = ["Region", "Notices"]
    fig_region = px.bar(
        r_counts.sort_values("Notices"),
        x="Notices",
        y="Region",
        orientation="h",
        color_discrete_sequence=["#0f766e"],
    )
    fig_region.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_region, use_container_width=True)

col_s, col_m = st.columns(2)

with col_s:
    st.subheader("Top 12 Primary Sectors (Excluding Unspecified)")
    s_counts = (
        filtered.loc[filtered["primary_sector"] != "Unspecified", "primary_sector"]
        .value_counts()
        .head(12)
        .reset_index()
    )
    s_counts.columns = ["Primary Sector", "Notices"]
    fig_sector = px.bar(
        s_counts.sort_values("Notices"),
        x="Notices",
        y="Primary Sector",
        orientation="h",
        color_discrete_sequence=["#4338ca"],
    )
    fig_sector.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_sector, use_container_width=True)

with col_m:
    st.subheader("Procurement Methods & Notice Types")
    m_counts = filtered["procurement_method_clean"].value_counts().reset_index()
    m_counts.columns = ["Method", "Notices"]
    fig_method = px.bar(
        m_counts.sort_values("Notices"),
        x="Notices",
        y="Method",
        orientation="h",
        color_discrete_sequence=["#b45309"],
    )
    fig_method.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_method, use_container_width=True)

col_t, col_d = st.columns(2)

with col_t:
    st.subheader("Daily Publication Trend")
    daily = filtered["publication_date"].value_counts().sort_index().reset_index()
    daily.columns = ["Publication Date", "Notices"]
    fig_trend = px.line(
        daily,
        x="Publication Date",
        y="Notices",
        markers=True,
        color_discrete_sequence=["#2563eb"],
    )
    fig_trend.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_trend, use_container_width=True)

with col_d:
    st.subheader("Deadline Duration Distribution (Valid >= 0 Days)")
    valid_dur_df = filtered[
        filtered["deadline_duration_days"].notna() & (filtered["deadline_duration_days"] >= 0)
    ]
    fig_dur = px.histogram(
        valid_dur_df,
        x="deadline_duration_days",
        nbins=30,
        color_discrete_sequence=["#0d9488"],
        labels={"deadline_duration_days": "Deadline Duration (Days)"},
    )
    fig_dur.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig_dur, use_container_width=True)

st.divider()

# D. Statistical Summary
st.subheader("Statistical Summary & Hypothesis Tests")
if STATS_JSON.exists():
    stats_data = json.loads(STATS_JSON.read_text(encoding="utf-8"))
    dur_stats = stats_data.get("descriptive_statistics", {}).get("deadline_duration_days_valid", {})
    if dur_stats:
        s1, s2, s3, s4, s5 = st.columns(5)
        s1.metric("Mean Duration (Days)", f"{dur_stats.get('mean', 0):.2f}")
        s2.metric("Median Duration (Days)", f"{dur_stats.get('median', 0):.1f}")
        s3.metric("Std Dev (Days)", f"{dur_stats.get('std_dev', 0):.2f}")
        s4.metric("Min / Max (Days)", f"{int(dur_stats.get('min', 0))} / {int(dur_stats.get('max', 0))}")
        ci = dur_stats.get("mean_95_ci")
        s5.metric("95% CI (Mean)", f"[{ci[0]:.2f}, {ci[1]:.2f}]" if ci else "N/A")

    for test in stats_data.get("statistical_tests", []):
        if test.get("executed"):
            with st.expander(test["test"]):
                st.write(f"**Hypothesis**: {test.get('hypothesis')}")
                st.write(f"**Suitability**: {test.get('suitability_rationale')}")
                st.write(
                    f"**Result**: `p-value = {test.get('p_value'):.4e}` | "
                    f"Significant at alpha=0.05: `{test.get('significant_at_alpha_0_05')}`"
                )
                st.caption(f"Limitations: {test.get('limitations')}")

st.divider()

# E. Data-Supported Analytical Insights
st.subheader("Data-Supported Analytical Insights (Current Selection)")
top_country_series = filtered.loc[filtered["country_name_clean"] != "Unspecified", "country_name_clean"].value_counts()
top_region_series = filtered.loc[filtered["region_clean"] != "Unspecified", "region_clean"].value_counts()
top_notice_series = filtered["notice_type_clean"].value_counts()
neg_dur_count = int((filtered["deadline_duration_days"].dropna() < 0).sum())

insights = []
if not top_country_series.empty:
    insights.append(
        f"**{top_country_series.index[0]}** has the highest number of procurement notices "
        f"({int(top_country_series.iloc[0]):,} notices) among specified countries in the current selection."
    )
if not top_region_series.empty:
    insights.append(
        f"**{top_region_series.index[0]}** is the most active World Bank region "
        f"({int(top_region_series.iloc[0]):,} notices)."
    )
if not top_notice_series.empty:
    pct = (int(top_notice_series.iloc[0]) / len(filtered)) * 100
    insights.append(
        f"**{top_notice_series.index[0]}** is the dominant notice type, representing **{pct:.1f}%** "
        f"({int(top_notice_series.iloc[0]):,} of {len(filtered):,}) of selected notices."
    )
if not valid_dur_df.empty:
    insights.append(
        f"Across {len(valid_dur_df):,} records with valid non-negative deadlines, "
        f"median duration is **{valid_dur_df['deadline_duration_days'].median():.1f} days** and "
        f"mean duration is **{valid_dur_df['deadline_duration_days'].mean():.2f} days**."
    )
if neg_dur_count > 0:
    insights.append(
        f"**{neg_dur_count}** record(s) have a deadline date earlier than the publication date and are flagged for data-quality investigation."
    )

for item in insights:
    st.markdown(f"- {item}")
