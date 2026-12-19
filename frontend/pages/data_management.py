"""Data Management page for CivicSpend AI (V2.0)."""

import streamlit as st

from components.styles import render_hero
from utils.api_client import (
    DEFAULT_API_BASE_URL,
    fetch_backend_endpoint,
    post_backend_endpoint,
)

render_hero(
    title="Data Management",
    subtitle="Authentic public procurement dataset registry, validation metrics, and PostgreSQL ingestion control.",
    badge="VERSION 2.0 DATA INTEGRATION",
)

st.caption(f"Backend Endpoint: `{DEFAULT_API_BASE_URL}`")

if st.button("Refresh Data Status"):
    st.rerun()

datasets_res = fetch_backend_endpoint("/api/v1/datasets")
status_res = fetch_backend_endpoint("/api/v1/datasets/status")
history_res = fetch_backend_endpoint("/api/v1/ingestion/history")

if not status_res["ok"]:
    st.error(f"Backend API unavailable: {status_res['error']}")
    st.info("Start the FastAPI backend (`uvicorn app.main:app --reload` inside `backend/`) to manage datasets.")
else:
    status_data = status_res["data"]
    db_connected = status_data.get("database_connected", False)

    if not db_connected:
        st.warning(
            "PostgreSQL is currently disconnected. Local file availability and validation metrics are shown below, "
            "but database ingestion requires an active PostgreSQL connection."
        )

    # 1. Dataset Availability & Total Imported Records
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Raw Dataset", "Available" if status_data.get("raw_file_available") else "Missing")
    col2.metric("Validated CSV", "Available" if status_data.get("processed_file_available") else "Missing")
    col3.metric(
        "PostgreSQL Records",
        f"{status_data.get('total_imported_records', 0):,}" if db_connected else "DB Offline",
    )
    last_ing = status_data.get("last_ingestion")
    col4.metric("Last Ingestion", last_ing["status"] if last_ing else "None")

    st.divider()

    # 2. Dataset Information, Source & Metadata
    st.subheader("Registered Dataset & Source")
    if datasets_res["ok"] and datasets_res["data"].get("datasets"):
        for ds in datasets_res["data"]["datasets"]:
            st.markdown(
                f"""
                - **Name**: {ds.get('name')} (`{ds.get('dataset_key')}`)
                - **Source**: {ds.get('source_name')} — [{ds.get('source_url')}]({ds.get('source_url')})
                - **License**: {ds.get('license_name')}
                - **Format**: `{ds.get('file_format')}` | **Remote Records**: `{ds.get('remote_record_count')}`
                - **Latest Local File**: `{ds.get('last_downloaded_file') or 'N/A'}` (Available locally: `{ds.get('available_locally')}`)
                """
            )
    else:
        st.info("No dataset metadata is registered yet. Run `python scripts/download_data.py` or trigger ingestion below.")

    st.divider()

    # 3. Data Validation Summary
    st.subheader("Data Validation Summary")
    val_sum = status_data.get("validation_summary")
    if val_sum:
        v1, v2, v3, v4 = st.columns(4)
        v1.metric("Examined", f"{val_sum.get('total_records_examined', 0):,}")
        v2.metric("Valid", f"{val_sum.get('valid_records', 0):,}")
        v3.metric("Rejected", f"{val_sum.get('invalid_or_rejected_records', 0):,}")
        v4.metric("Duplicates", f"{val_sum.get('duplicate_records', 0):,}")
        st.caption(f"Last validated at: `{val_sum.get('processed_at')}`")
    else:
        st.info("No validation report found yet. Run `python scripts/validate_data.py` to generate quality metrics.")

    st.divider()

    # 4. Controlled Data Ingestion Action
    st.subheader("Controlled Data Ingestion")
    with st.form("ingestion_trigger_form"):
        limit_val = st.number_input("Records to Acquire (most recent)", min_value=100, max_value=50000, value=2000, step=500)
        force_dl = st.checkbox("Force re-download from World Bank API", value=False)
        allow_reingest = st.checkbox("Allow re-ingestion if SHA-256 already ingested", value=False)
        submitted = st.form_submit_button("Run Ingestion Pipeline", type="primary", disabled=not db_connected)

        if submitted:
            res = post_backend_endpoint(
                "/api/v1/ingestion/run",
                payload={
                    "dataset_key": "world_bank_procurement_notices_ds00979",
                    "limit": int(limit_val),
                    "force_download": force_dl,
                    "allow_reingest": allow_reingest,
                },
            )
            if res["ok"]:
                st.success(f"Ingestion scheduled (Run UUID: `{res['data'].get('run_uuid')}`). Click Refresh Data Status to monitor.")
            else:
                st.error(f"Could not start ingestion: {res['error']}")

    st.divider()

    # 5. Ingestion History
    st.subheader("Ingestion History")
    if history_res["ok"] and history_res["data"].get("runs"):
        st.table(history_res["data"]["runs"])
    elif not db_connected:
        st.info("Ingestion history requires an active PostgreSQL connection.")
    else:
        st.info("No ingestion runs recorded in PostgreSQL yet.")
