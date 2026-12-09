"""admin_login_links and admin_sessions: Rule Studio sign-in (ADR-0014)

Revision ID: 0009
Revises: 0008
Create Date: 2026-11-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "admin_login_links",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email_index", sa.LargeBinary(), nullable=False),
        sa.Column("link_ct", sa.LargeBinary(), nullable=True),
        sa.Column("token_hash", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_admin_login_links_email_index", "admin_login_links", ["email_index"])
    op.create_table(
        "admin_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email_index", sa.LargeBinary(), nullable=False),
        sa.Column("email_ct", sa.LargeBinary(), nullable=False),
        sa.Column("token_hash", sa.LargeBinary(), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_admin_sessions_email_index", "admin_sessions", ["email_index"])


def downgrade() -> None:
    op.drop_index("ix_admin_sessions_email_index", table_name="admin_sessions")
    op.drop_table("admin_sessions")
    op.drop_index("ix_admin_login_links_email_index", table_name="admin_login_links")
    op.drop_table("admin_login_links")
