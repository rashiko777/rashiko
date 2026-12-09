"""Order lifecycle. Only these transitions are allowed; anything else is a bug."""

from enum import StrEnum
from typing import Final


class OrderStatus(StrEnum):
    PENDING_PAYMENT = "pending_payment"
    PAID = "paid"
    GENERATING = "generating"
    DELIVERED = "delivered"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    REFUNDED = "refunded"
    """The payment was refunded in full (Razorpay refund webhook)."""


S = OrderStatus
TRANSITIONS: Final[dict[OrderStatus, frozenset[OrderStatus]]] = {
    S.PENDING_PAYMENT: frozenset({S.PAID, S.CANCELLED, S.EXPIRED}),
    S.PAID: frozenset({S.GENERATING, S.FAILED, S.REFUNDED}),  # failed: generation gave up
    S.GENERATING: frozenset({S.DELIVERED, S.FAILED, S.REFUNDED}),
    S.FAILED: frozenset({S.GENERATING, S.REFUNDED}),  # retry, or give the money back
    S.DELIVERED: frozenset({S.REFUNDED}),
    S.CANCELLED: frozenset(),
    S.EXPIRED: frozenset(),
    S.REFUNDED: frozenset(),
}


class InvalidTransitionError(ValueError):
    pass


def check_transition(current: OrderStatus, new: OrderStatus) -> None:
    if new not in TRANSITIONS[current]:
        raise InvalidTransitionError(f"order cannot go from {current} to {new}")
