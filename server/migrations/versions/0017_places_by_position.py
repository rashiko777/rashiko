"""index places by position, for "the town nearest to me"

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-11
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index("ix_places_position", "places", ["latitude", "longitude"])


def downgrade() -> None:
    op.drop_index("ix_places_position", table_name="places")
