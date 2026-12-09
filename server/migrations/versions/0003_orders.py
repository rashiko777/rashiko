"""orders, order_subject, order_contact: purchases with encrypted personal data

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-26
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "orders",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("product_id", sa.String(64), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("chart_style", sa.String(8), nullable=False),
        sa.Column("profile_id", sa.String(64), nullable=False),
        sa.Column("status_token_hash", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("purge_after", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending_payment', 'paid', 'generating', 'delivered', 'failed', "
            "'cancelled', 'expired')",
            name="ck_orders_status",
        ),
        sa.CheckConstraint(
            "chart_style IN ('north', 'south', 'both')", name="ck_orders_chart_style"
        ),
        sa.CheckConstraint("amount > 0", name="ck_orders_amount"),
    )
    op.create_index("ix_orders_purge_after", "orders", ["purge_after"])
    op.create_table(
        "order_subject",
        sa.Column(
            "order_id", sa.Uuid(), sa.ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("ciphertext", sa.LargeBinary(), nullable=False),
    )
    op.create_table(
        "order_contact",
        sa.Column(
            "order_id", sa.Uuid(), sa.ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("email_ct", sa.LargeBinary(), nullable=False),
        sa.Column("email_index", sa.LargeBinary(), nullable=False),
        sa.Column("phone_ct", sa.LargeBinary(), nullable=True),
        sa.Column("phone_index", sa.LargeBinary(), nullable=True),
    )
    op.create_index("ix_order_contact_email_index", "order_contact", ["email_index"])
    op.create_index("ix_order_contact_phone_index", "order_contact", ["phone_index"])


def downgrade() -> None:
    op.drop_index("ix_order_contact_phone_index", table_name="order_contact")
    op.drop_index("ix_order_contact_email_index", table_name="order_contact")
    op.drop_table("order_contact")
    op.drop_table("order_subject")
    op.drop_index("ix_orders_purge_after", table_name="orders")
    op.drop_table("orders")
