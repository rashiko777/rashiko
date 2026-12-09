"""orders and payments may be 'refunded' (Razorpay refund webhook)

Revision ID: 0014
Revises: 0013
Create Date: 2026-11-27
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ORDERS = "('pending_payment', 'paid', 'generating', 'delivered', 'failed', 'cancelled', 'expired'"


def upgrade() -> None:
    op.drop_constraint("ck_orders_status", "orders", type_="check")
    op.create_check_constraint("ck_orders_status", "orders", f"status IN {ORDERS}, 'refunded')")
    op.drop_constraint("ck_payments_status", "payments", type_="check")
    op.create_check_constraint(
        "ck_payments_status", "payments", "status IN ('created', 'paid', 'failed', 'refunded')"
    )


def downgrade() -> None:
    op.drop_constraint("ck_payments_status", "payments", type_="check")
    op.create_check_constraint(
        "ck_payments_status", "payments", "status IN ('created', 'paid', 'failed')"
    )
    op.drop_constraint("ck_orders_status", "orders", type_="check")
    op.create_check_constraint("ck_orders_status", "orders", f"status IN {ORDERS})")
