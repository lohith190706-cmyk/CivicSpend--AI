"""Tests for V4.0 Phase 3 SQL BI Dashboard & SQL Explorer components."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

from utils.sql_explorer_catalog import SQL_EXPLORER_CATALOG


def test_sql_explorer_catalog_covers_required_concepts() -> None:
    all_concepts = {c for entry in SQL_EXPLORER_CATALOG for c in entry["concepts"]}
    for required in (
        "GROUP BY",
        "HAVING",
        "JOIN",
        "CTE",
        "CASE WHEN",
        "ROW_NUMBER",
        "RANK",
        "DENSE_RANK",
        "LAG",
        "Running Total",
    ):
        assert required in all_concepts, f"Missing required SQL Explorer concept: {required}"


def test_sql_explorer_entries_have_complete_metadata_and_read_only_sql() -> None:
    assert len(SQL_EXPLORER_CATALOG) >= 5
    for entry in SQL_EXPLORER_CATALOG:
        assert entry["business_question"].strip()
        assert entry["expected_structure"].strip()
        assert entry["business_interpretation"].strip()
        sql_upper = entry["sql"].upper()
        assert "SELECT" in sql_upper
        for forbidden in ("DROP ", "DELETE ", "TRUNCATE ", "ALTER ", "INSERT ", "UPDATE "):
            assert forbidden not in sql_upper


def test_streamlit_pages_parse_cleanly() -> None:
    for rel_path in (
        "frontend/app.py",
        "frontend/pages/analytics_dashboard.py",
        "frontend/pages/sql_analytics_dashboard.py",
    ):
        src = (PROJECT_ROOT / rel_path).read_text(encoding="utf-8")
        ast.parse(src, filename=rel_path)
        assert "st.text_area" not in src  # No unrestricted user SQL input box
