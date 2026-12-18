"""About page for CivicSpend AI."""

import streamlit as st

from components.styles import render_hero

render_hero(
    title="About CivicSpend AI",
    subtitle="Engineering principles, technology stack, and governance standards.",
)

st.subheader("Technology Stack (V1.0)")
col1, col2 = st.columns(2)
with col1:
    st.markdown(
        """
        **Backend & Data Layer**
        - Python & FastAPI
        - Uvicorn ASGI Server
        - SQLAlchemy 2.x & Alembic
        - Pydantic v2 Settings & Validation
        - PostgreSQL
        """
    )
with col2:
    st.markdown(
        """
        **Frontend & DevOps**
        - Streamlit
        - Docker & Docker Compose
        - Pytest Automated Testing
        - Environment-Driven Configuration
        - Structured JSON Logging
        """
    )

st.subheader("Engineering & Security Principles")
st.markdown(
    """
    - **Zero Fabricated Data**: No synthetic procurement metrics or placeholder charts are presented as real insights.
    - **Honest Health Reporting**: Database connectivity is verified directly and never masked as operational when offline.
    - **Secret Hygiene**: Credentials and connection strings are never hardcoded or exposed via API responses.
    - **Modular Architecture**: Clear separation between API routes, service logic, database sessions, and UI presentation.
    """
)
