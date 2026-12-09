"""rule_versions.based_on and at most one open change (draft or in review) per rule

Revision ID: 0011
Revises: 0010
Create Date: 2026-11-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("rule_versions", sa.Column("based_on", sa.Integer(), nullable=True))
    op.create_index(
        "uq_rule_versions_open",
        "rule_versions",
        ["rule_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('draft', 'in_review')"),
    )


def downgrade() -> None:
    op.drop_index("uq_rule_versions_open", table_name="rule_versions")
    op.drop_column("rule_versions", "based_on")
