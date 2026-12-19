"""Add integrity metadata for privacy-minimised export artifacts.

Revision ID: 0005_export_artifacts
Revises: 0004_non_research_enrollment
"""

import sqlalchemy as sa
from alembic import op


revision = "0005_export_artifacts"
down_revision = "0004_non_research_enrollment"
branch_labels = None
depends_on = None


def upgrade():
    # See 0004: a historical metadata-backed migration may already have these
    # fields on a newly created database.
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("export_jobs")}
    if "artifact_name" not in columns:
        op.add_column("export_jobs", sa.Column("artifact_name", sa.String(length=180), nullable=True))
    if "artifact_hash" not in columns:
        op.add_column("export_jobs", sa.Column("artifact_hash", sa.String(length=64), nullable=True))
    if "row_count" not in columns:
        op.add_column("export_jobs", sa.Column("row_count", sa.Integer(), nullable=False, server_default="0"))


def downgrade():
    op.drop_column("export_jobs", "row_count")
    op.drop_column("export_jobs", "artifact_hash")
    op.drop_column("export_jobs", "artifact_name")
