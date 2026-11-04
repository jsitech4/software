"""Add server-side OIDC authorization attempts.

Revision ID: 0002_oidc_attempts
Revises: 0001_initial
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_oidc_attempts"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "oidc_attempts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("state", sa.String(length=128), nullable=False, unique=True),
        sa.Column("nonce", sa.String(length=128), nullable=False),
        sa.Column("code_verifier", sa.String(length=128), nullable=False),
        sa.Column("return_path", sa.String(length=240), nullable=False),
        sa.Column("step_up_for_session_id", sa.String(length=36)),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_oidc_attempts_state", "oidc_attempts", ["state"])
    op.create_index("ix_oidc_attempts_expires_at", "oidc_attempts", ["expires_at"])


def downgrade():
    op.drop_table("oidc_attempts")
