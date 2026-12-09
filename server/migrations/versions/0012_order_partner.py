"""order_subject.partner_ciphertext: the second person of a matching (Kundli Milan)

Revision ID: 0012
Revises: 0011
Create Date: 2026-11-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("order_subject", sa.Column("partner_ciphertext", sa.LargeBinary(), nullable=True))


def downgrade() -> None:
    op.drop_column("order_subject", "partner_ciphertext")
