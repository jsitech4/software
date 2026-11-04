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
