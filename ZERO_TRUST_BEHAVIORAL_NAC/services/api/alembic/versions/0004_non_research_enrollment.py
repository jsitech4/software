"""Mark local functional enrollment runs as non-research.

Revision ID: 0004_non_research_enrollment
Revises: 0003_research_operations
"""

import sqlalchemy as sa
from alembic import op


revision = "0004_non_research_enrollment"
down_revision = "0003_research_operations"
branch_labels = None
depends_on = None


def upgrade():
    # 0003 historically created tables from live metadata. A fresh database
    # built by that revision can already contain this later column; preserve a
    # safe upgrade path for both historical and explicit schemas.
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("enrollment_runs")}
    if "non_research_test" not in columns:
        op.add_column(
            "enrollment_runs",
            sa.Column(
                "non_research_test",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
        )


def downgrade():
    op.drop_column("enrollment_runs", "non_research_test")
