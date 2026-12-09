"""audit_log: who did what to which order (ids only, never personal data)

Revision ID: 0001
Revises:
Create Date: 2026-11-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "audit_log",
        sa.Column("id", sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column("at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("actor", sa.String(64), nullable=False),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("order_id", sa.Uuid(), nullable=True),
    )
    op.create_index("ix_audit_log_order_id", "audit_log", ["order_id"])


def downgrade() -> None:
    op.drop_index("ix_audit_log_order_id", table_name="audit_log")
    op.drop_table("audit_log")
