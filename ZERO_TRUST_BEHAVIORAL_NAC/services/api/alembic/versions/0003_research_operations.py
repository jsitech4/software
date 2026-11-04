"""Add research operations and enforcement evidence tables.

Revision ID: 0003_research_operations
Revises: 0002_oidc_attempts
"""
from alembic import op
from app.models import (
    AuthorizationDecision,
    EnforcementAction,
    EnrollmentRun,
    ExperimentResult,
    ExperimentRun,
    ExportJob,
    ModelVersion,
    Policy,
    RegisteredDevice,
    ResearchDataRetentionAction,
    Resource,
)

revision = "0003_research_operations"
down_revision = "0002_oidc_attempts"
branch_labels = None
depends_on = None

TABLES = [
    RegisteredDevice.__table__, EnrollmentRun.__table__, ModelVersion.__table__,
    Policy.__table__, Resource.__table__, AuthorizationDecision.__table__,
    EnforcementAction.__table__, ExperimentRun.__table__, ExperimentResult.__table__,
    ExportJob.__table__, ResearchDataRetentionAction.__table__,
]


def upgrade():
    from app.models import Base
    Base.metadata.create_all(op.get_bind(), tables=TABLES)


def downgrade():
    for table in reversed(TABLES):
        table.drop(op.get_bind())
