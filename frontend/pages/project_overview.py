"""Project Overview page for CivicSpend AI."""

import streamlit as st

from components.styles import render_hero

render_hero(
    title="Project Overview",
    subtitle="Architectural scope, objectives, and phased delivery roadmap for CivicSpend AI.",
)

st.subheader("Core Objectives")
st.markdown(
    """
    CivicSpend AI is being built in disciplined, verifiable stages to ensure data integrity and
    production-grade engineering:

    - **Government Expenditure Patterns**: Track multi-year and fiscal-period public spending.
    - **Department-Wise Spending**: Compare budget utilization across public agencies.
    - **Vendor Performance & Contract Distribution**: Evaluate supplier concentration and delivery timelines.
    - **Unusual Expenditure Detection**: Identify statistical and behavioral anomalies in procurement records.
    - **Procurement Document Intelligence**: Enable grounded Q&A over tenders and contract documents.
    """
)

st.subheader("Version Roadmap")
roadmap_rows = [
    {"Version": "V1.0 (Current)", "Focus": "Foundation & Architecture", "Scope": "FastAPI backend, PostgreSQL + Alembic setup, Streamlit shell, Docker, Pytest, Documentation"},
    {"Version": "V2.0 (Planned)", "Focus": "Data Ingestion & SQL Analytics", "Scope": "Authentic dataset ingestion, normalized schema, EDA, and core spending metrics"},
    {"Version": "V3.0 (Planned)", "Focus": "BI & Machine Learning", "Scope": "Interactive dashboards, Power BI integration, and anomaly detection models"},
    {"Version": "V4.0 (Planned)", "Focus": "RAG & Conversational AI", "Scope": "Procurement document indexing, vector search, and grounded LLM analytics"},
]
st.table(roadmap_rows)

st.info(
    "Analytics modules and dataset visualizations are intentionally deferred to V2.0+ "
    "to keep the V1.0 foundation clean, modular, and thoroughly tested."
)
