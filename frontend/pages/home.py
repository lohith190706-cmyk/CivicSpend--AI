"""Home page for CivicSpend AI."""

import streamlit as st

from components.styles import render_hero

render_hero(
    title="CivicSpend AI",
    subtitle=(
        "AI-Powered Public Procurement Analytics & Intelligence Platform — "
        "bringing transparency, structured oversight, and analytical rigor to public expenditure."
    ),
)

st.info(
    "Version 1.0 Foundation Release: Procurement analytics, interactive dashboards, "
    "machine learning models, and document intelligence will be introduced progressively in future versions."
)

st.subheader("Platform Purpose")
st.write(
    "CivicSpend AI is designed to analyze authentic public procurement datasets so analysts, "
    "auditors, and civic stakeholders can understand how public funds are allocated and spent."
)

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown(
        """
        <div class="civic-card">
            <h4>Expenditure & Department Insights</h4>
            <p>Planned for future versions: structured analysis of government expenditure patterns and department-wise spending.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with col2:
    st.markdown(
        """
        <div class="civic-card">
            <h4>Vendor & Contract Intelligence</h4>
            <p>Planned for future versions: vendor performance tracking, contract distribution, and procurement trend monitoring.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with col3:
    st.markdown(
        """
        <div class="civic-card">
            <h4>Anomaly & Document AI</h4>
            <p>Planned for future versions: unusual expenditure detection, RAG-based contract search, and conversational analytics.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.divider()
st.subheader("Analytics Workspace Status")
st.warning(
    "No procurement datasets are loaded in Version 1.0. "
    "Use the **System Status** page in the sidebar to verify backend API and PostgreSQL connectivity."
)
