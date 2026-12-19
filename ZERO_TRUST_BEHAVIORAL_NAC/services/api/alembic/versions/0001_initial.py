"""initial authoritative data model

Revision ID: 0001_initial
"""
from alembic import op
from app.models import AuditEvent, Base, BehaviorWindow, ConsentRecord, RiskAssessment, Session, User
revision='0001_initial'; down_revision=None; branch_labels=None; depends_on=None

# Keep this historical migration explicit. Importing every table from the
# evolving SQLAlchemy metadata would make a fresh database receive tables that
# belong to later Alembic revisions, causing duplicate-table failures.
TABLES = [
    User.__table__,
    ConsentRecord.__table__,
    Session.__table__,
    BehaviorWindow.__table__,
    RiskAssessment.__table__,
    AuditEvent.__table__,
]


def upgrade():
    Base.metadata.create_all(op.get_bind(), tables=TABLES)


def downgrade():
    for table in reversed(TABLES):
        table.drop(op.get_bind())

