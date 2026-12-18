"""System Status page for CivicSpend AI."""

import streamlit as st

from components.styles import render_hero
from utils.api_client import DEFAULT_API_BASE_URL, fetch_backend_endpoint

render_hero(
    title="System Status",
    subtitle="Live connectivity check for the FastAPI backend and PostgreSQL database.",
)

st.caption(f"Configured Backend Endpoint: `{DEFAULT_API_BASE_URL}`")

if st.button("Refresh Status", type="primary"):
    st.rerun()

root_health = fetch_backend_endpoint("/health")
api_health = fetch_backend_endpoint("/api/v1/health")
system_info = fetch_backend_endpoint("/api/v1/system/info")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Backend API")
    if root_health["ok"]:
        data = root_health["data"]
        st.success(f"Operational — {data.get('application', 'CivicSpend AI')} v{data.get('version', '1.0.0')}")
    else:
        st.error(f"Unavailable — {root_health['error']}")

with col2:
    st.subheader("PostgreSQL Database")
    if api_health["ok"]:
        db = api_health["data"].get("database", {})
        if db.get("connected"):
            st.success(f"Connected — {db.get('detail', 'PostgreSQL connection verified.')}")
        else:
            st.warning(f"Disconnected — {db.get('detail', 'PostgreSQL database is unreachable.')}")
    else:
        st.warning("Unknown — Backend API must be reachable to inspect database connectivity.")

st.divider()
st.subheader("Non-Sensitive System Metadata")
if system_info["ok"]:
    info = system_info["data"]
    st.json(
        {
            "application": info.get("application"),
            "version": info.get("version"),
            "environment": info.get("environment"),
            "api_prefix": info.get("api_prefix"),
            "python_version": info.get("python_version"),
            "database_status": info.get("database", {}).get("status"),
            "capabilities": info.get("capabilities"),
        }
    )
else:
    st.info(
        "Start the FastAPI backend (`uvicorn app.main:app --reload` inside `backend/`) "
        "to view live system metadata."
    )
