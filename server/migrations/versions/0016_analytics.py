"""first-party analytics events (ADR-0016)

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-11
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: str | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "analytics_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("name", sa.String(40), nullable=False),
        sa.Column("visitor_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=True),
        sa.Column("path", sa.String(200), nullable=True),
        sa.Column("referrer", sa.String(100), nullable=True),
        sa.Column("device", sa.String(10), nullable=True),
        sa.Column("browser", sa.String(20), nullable=True),
        sa.Column("os", sa.String(20), nullable=True),
        sa.Column("region", sa.String(40), nullable=True),
        sa.Column("language", sa.String(10), nullable=True),
        sa.Column("detail", sa.String(60), nullable=True),
    )
    op.create_index("ix_analytics_events_occurred_at", "analytics_events", ["occurred_at"])


def downgrade() -> None:
    op.drop_table("analytics_events")
