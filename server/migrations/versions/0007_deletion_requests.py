"""deletion_requests (erasure confirmed by emailed link) and jobs.ref_id

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "deletion_requests",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email_index", sa.LargeBinary(), nullable=False),
        sa.Column("link_ct", sa.LargeBinary(), nullable=True),
        sa.Column("token_hash", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_orders", sa.Integer(), nullable=True),
    )
    op.create_index("ix_deletion_requests_email_index", "deletion_requests", ["email_index"])
    op.add_column("jobs", sa.Column("ref_id", sa.Uuid(), nullable=True))


def downgrade() -> None:
    op.drop_column("jobs", "ref_id")
    op.drop_index("ix_deletion_requests_email_index", table_name="deletion_requests")
    op.drop_table("deletion_requests")
