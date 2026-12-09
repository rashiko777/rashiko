"""report_files.rule_set_version: which interpretation rules a report used

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("report_files", sa.Column("rule_set_version", sa.String(32), nullable=True))


def downgrade() -> None:
    op.drop_column("report_files", "rule_set_version")
