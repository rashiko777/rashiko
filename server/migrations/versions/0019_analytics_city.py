"""analytics: the approximate city and country of each event (from the IP, which is not kept)

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("analytics_events", sa.Column("city", sa.String(80), nullable=True))
    op.add_column("analytics_events", sa.Column("country_code", sa.String(2), nullable=True))
    op.add_column("analytics_events", sa.Column("latitude", sa.Float(), nullable=True))
    op.add_column("analytics_events", sa.Column("longitude", sa.Float(), nullable=True))


def downgrade() -> None:
    for column in ("longitude", "latitude", "country_code", "city"):
        op.drop_column("analytics_events", column)
