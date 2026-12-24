# CivicSpend AI V4.0 — SQL BI Dashboard Guide

## Accessing the Dashboard
1. Start the FastAPI backend (with PostgreSQL 17 running):
   ```powershell
   cd backend
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
2. Start Streamlit in a second terminal:
   ```powershell
   cd frontend
   streamlit run app.py
   ```
3. Select **SQL BI & Explorer (V4.0)** from the sidebar navigation.

## Dashboard Sections
- **Overview**: 7 live KPI cards (`Notices`, `Projects`, `Countries`, `Regions`, `Sectors`, `Notice Types`, `Methods`) sourced from `GET /api/v1/analytics/sql/overview`.
- **Country Intelligence**: Top 10 countries horizontal Plotly bar chart (`GET /api/v1/analytics/sql/countries`).
- **Sector Intelligence**: Top 10 primary sectors horizontal Plotly bar chart (`GET /api/v1/analytics/sql/sectors`).
- **Regional Intelligence**: Regional notice distribution Plotly bar chart (`GET /api/v1/analytics/sql/regions`).
- **Procurement Method Analysis**: Procurement methods distribution Plotly bar chart (`GET /api/v1/analytics/sql/methods`).
- **Trend Analysis**: Monthly notice counts + cumulative running total Plotly chart (`GET /api/v1/analytics/sql/trends`).
- **Project Intelligence**: Top 10 active World Bank projects table (`GET /api/v1/analytics/sql/projects`).

## Parameterized Filtering & Caching
- Sidebar filters (`Country`, `Region`, `Primary Sector`, `Procurement Method`, `Notice Type`) forward URL-encoded query parameters directly to `/api/v1/analytics/sql/*`.
- API calls use `@st.cache_data(ttl=120)` so UI rerenders avoid redundant requests without caching data indefinitely.
