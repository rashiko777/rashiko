"""admin people: members added from the dashboard; trusted devices on sessions

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-12
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0018"
down_revision: str | None = "0017"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "admin_members",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email_index", sa.LargeBinary(), nullable=False, unique=True),
        sa.Column("email_ct", sa.LargeBinary(), nullable=False),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "admin_sessions",
        sa.Column("trusted", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column("admin_sessions", sa.Column("device", sa.String(60), nullable=True))
    op.add_column(
        "admin_sessions", sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("admin_sessions", "last_seen_at")
    op.drop_column("admin_sessions", "device")
    op.drop_column("admin_sessions", "trusted")
    op.drop_table("admin_members")
