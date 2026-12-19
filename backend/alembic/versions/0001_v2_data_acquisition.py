"""Create V2.0 dataset_metadata, ingestion_runs, and procurement_staging tables.

Revision ID: 0001_v2_data_acquisition
Revises:
Create Date: 2026-12-19

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_v2_data_acquisition"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "dataset_metadata",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dataset_key", sa.String(length=128), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("source_name", sa.String(length=255), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("license_name", sa.String(length=128), nullable=False),
        sa.Column("license_url", sa.Text(), nullable=True),
        sa.Column("file_format", sa.String(length=32), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("remote_record_count", sa.Integer(), nullable=True),
        sa.Column("last_downloaded_file", sa.String(length=512), nullable=True),
        sa.Column("last_file_sha256", sa.String(length=64), nullable=True),
        sa.Column("last_download_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_key"),
    )
    op.create_index("ix_dataset_metadata_dataset_key", "dataset_metadata", ["dataset_key"], unique=True)

    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dataset_id", sa.Integer(), nullable=False),
        sa.Column("run_uuid", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("source_file", sa.String(length=512), nullable=True),
        sa.Column("file_sha256", sa.String(length=64), nullable=True),
        sa.Column("total_examined", sa.Integer(), nullable=False),
        sa.Column("valid_records", sa.Integer(), nullable=False),
        sa.Column("rejected_records", sa.Integer(), nullable=False),
        sa.Column("inserted_records", sa.Integer(), nullable=False),
        sa.Column("skipped_duplicates", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["dataset_id"], ["dataset_metadata.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_uuid"),
    )
    op.create_index("ix_ingestion_runs_dataset_id", "ingestion_runs", ["dataset_id"], unique=False)
    op.create_index("ix_ingestion_runs_file_sha256", "ingestion_runs", ["file_sha256"], unique=False)
    op.create_index("ix_ingestion_runs_run_uuid", "ingestion_runs", ["run_uuid"], unique=True)
    op.create_index("ix_ingestion_runs_status", "ingestion_runs", ["status"], unique=False)

    op.create_table(
        "procurement_staging",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dataset_id", sa.Integer(), nullable=False),
        sa.Column("ingestion_run_id", sa.Integer(), nullable=False),
        sa.Column("source_record_id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.String(length=64), nullable=True),
        sa.Column("project_name", sa.Text(), nullable=True),
        sa.Column("bid_description", sa.Text(), nullable=True),
        sa.Column("country_code", sa.String(length=16), nullable=True),
        sa.Column("country_name", sa.String(length=128), nullable=True),
        sa.Column("region", sa.String(length=128), nullable=True),
        sa.Column("sector", sa.Text(), nullable=True),
        sa.Column("notice_type", sa.String(length=128), nullable=True),
        sa.Column("procurement_category", sa.String(length=128), nullable=True),
        sa.Column("procurement_method", sa.String(length=128), nullable=True),
        sa.Column("publication_date", sa.Date(), nullable=True),
        sa.Column("deadline_date", sa.Date(), nullable=True),
        sa.Column("publication_fiscal_year", sa.Integer(), nullable=True),
        sa.Column("publication_calendar_year", sa.Integer(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("raw_payload", sa.JSON(), nullable=True),
        sa.Column("downloaded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["dataset_metadata.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["ingestion_run_id"], ["ingestion_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_id", "source_record_id", name="uq_staging_dataset_source_record"),
    )
    op.create_index("ix_procurement_staging_country_code", "procurement_staging", ["country_code"], unique=False)
    op.create_index("ix_procurement_staging_dataset_id", "procurement_staging", ["dataset_id"], unique=False)
    op.create_index("ix_procurement_staging_ingestion_run_id", "procurement_staging", ["ingestion_run_id"], unique=False)
    op.create_index("ix_procurement_staging_notice_type", "procurement_staging", ["notice_type"], unique=False)
    op.create_index("ix_procurement_staging_project_id", "procurement_staging", ["project_id"], unique=False)
    op.create_index("ix_procurement_staging_publication_date", "procurement_staging", ["publication_date"], unique=False)
    op.create_index("ix_staging_country_pubdate", "procurement_staging", ["country_code", "publication_date"], unique=False)


def downgrade() -> None:
    op.drop_table("procurement_staging")
    op.drop_table("ingestion_runs")
    op.drop_table("dataset_metadata")
