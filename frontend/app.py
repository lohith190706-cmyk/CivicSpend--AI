"""Main Streamlit entrypoint for CivicSpend AI."""

import streamlit as st

from components.styles import apply_theme

st.set_page_config(
    page_title="CivicSpend AI",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()

with st.sidebar:
    st.markdown("### CivicSpend AI")
    st.caption("Public Procurement Intelligence")
    st.divider()

pages = [
    st.Page("pages/home.py", title="Home", icon="🏠", default=True),
    st.Page("pages/project_overview.py", title="Project Overview", icon="📋"),
    st.Page("pages/analytics_dashboard.py", title="Analytics Dashboard", icon="📊"),
    st.Page("pages/data_management.py", title="Data Management", icon="🗄️"),
    st.Page("pages/system_status.py", title="System Status", icon="🩺"),
    st.Page("pages/about.py", title="About CivicSpend AI", icon="ℹ️"),
]

navigation = st.navigation(pages)

with st.sidebar:
    st.divider()
    st.caption("Version 3.0.0 — EDA & Statistics")

navigation.run()
