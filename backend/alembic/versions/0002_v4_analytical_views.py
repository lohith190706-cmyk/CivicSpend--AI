"""Create V4.0 Phase 2 PostgreSQL analytical views.

Revision ID: 0002_v4_analytical_views
Revises: 0001_v2_data_acquisition
Create Date: 2026-12-24

"""

from pathlib import Path
from typing import Sequence, Union

from alembic import op

revision: str = "0002_v4_analytical_views"
down_revision: Union[str, None] = "0001_v2_data_acquisition"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_VIEWS_SQL_PATH = Path(__file__).resolve().parent.parent.parent.parent / "sql" / "v4_analytics" / "09_create_analytical_views.sql"


def upgrade() -> None:
    sql_text = _VIEWS_SQL_PATH.read_text(encoding="utf-8")
    op.execute(sql_text)


def downgrade() -> None:
    for view_name in (
        "vw_project_rankings",
        "vw_monthly_trends",
        "vw_notice_type_summary",
        "vw_procurement_method_summary",
        "vw_region_summary",
        "vw_sector_summary",
        "vw_country_summary",
        "vw_procurement_cleaned",
    ):
        op.execute(f"DROP VIEW IF EXISTS {view_name};")
