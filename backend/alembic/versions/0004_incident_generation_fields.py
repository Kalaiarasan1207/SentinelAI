"""extend incidents table for incident generation

Revision ID: 0004_incident_generation_fields
Revises: 0003_sigma_rule_states
Create Date: 2026-07-17

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0004_incident_generation_fields"
down_revision: Union[str, None] = "0003_sigma_rule_states"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("incidents", sa.Column("detection_id", sa.String(length=64), nullable=True))
    op.add_column("incidents", sa.Column("threat_type", sa.String(length=128), nullable=True))
    op.add_column("incidents", sa.Column("risk_score", sa.Integer(), nullable=True))
    op.add_column("incidents", sa.Column("evidence", postgresql.JSONB(), nullable=True))
    op.add_column("incidents", sa.Column("timeline", postgresql.JSONB(), nullable=True))
    op.create_index("ix_incidents_detection_id", "incidents", ["detection_id"])


def downgrade() -> None:
    op.drop_index("ix_incidents_detection_id", table_name="incidents")
    op.drop_column("incidents", "timeline")
    op.drop_column("incidents", "evidence")
    op.drop_column("incidents", "risk_score")
    op.drop_column("incidents", "threat_type")
    op.drop_column("incidents", "detection_id")