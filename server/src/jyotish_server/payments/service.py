"""Payment flow: start a gateway payment, confirm the checkout, process webhooks.

The webhook is the source of truth; the browser's checkout confirmation only makes the status page
update sooner. Both paths are idempotent and lock the payment row, so they can arrive in any order
and any number of times.
"""

import datetime as dt
import uuid

import structlog
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from jyotish_server.db import AuditLog, Order, Payment, WebhookEvent
from jyotish_server.fulfilment import GENERATE_REPORT
from jyotish_server.jobs import enqueue
from jyotish_server.orders import OrderError, OrderStatus, check_transition, find_order
from jyotish_server.orders.status import TRANSITIONS
from jyotish_server.payments.gateway import PaymentEvent, PaymentEventKind, PaymentGateway

log = structlog.get_logger()


class CheckoutInfo(BaseModel):
    """What the browser needs to open the gateway's checkout widget."""

    model_config = ConfigDict(frozen=True)

    gateway: str
    public_key: str
    gateway_order_id: str
    amount: int
    currency: str


def _not_found() -> OrderError:
    return OrderError("order_not_found", "Order not found.")


def start_payment(
    session: Session, gateway: PaymentGateway, order_id: uuid.UUID, token: str, now: dt.datetime
) -> CheckoutInfo:
    """Create (or reuse) the gateway order for an unpaid order."""
    order = find_order(session, order_id, token, for_update=True)
    if order is None:
        raise _not_found()
    if order.status != OrderStatus.PENDING_PAYMENT:
        raise OrderError(
            "not_payable", "This order is already paid or closed.", status=order.status
        )
    existing = session.scalars(
        select(Payment).where(
            Payment.order_id == order.id,
            Payment.status == "created",
            Payment.gateway == gateway.name,
        )
    ).first()
    if existing is not None:
        gateway_order_id = existing.gateway_order_id
    else:
        created = gateway.create_order(
            amount=order.amount, currency=order.currency, receipt=str(order.id)
        )
        gateway_order_id = created.gateway_order_id
        session.add(
            Payment(
                id=uuid.uuid4(),
                order_id=order.id,
                gateway=gateway.name,
                gateway_order_id=gateway_order_id,
                status="created",
                amount=order.amount,
                currency=order.currency,
                created_at=now,
                updated_at=now,
            )
        )
        log.info("payment_started", order_id=str(order.id), gateway=gateway.name)
    return CheckoutInfo(
        gateway=gateway.name,
        public_key=gateway.public_key,
        gateway_order_id=gateway_order_id,
        amount=order.amount,
        currency=order.currency,
    )


def release_free_order(session: Session, order_id: uuid.UUID, now: dt.datetime) -> None:
    """A free order (amount 0) needs no payment: it goes straight to making the report."""
    order = session.scalars(select(Order).where(Order.id == order_id).with_for_update()).one()
    if order.amount != 0:
        raise ValueError("only a free order can skip payment")
    check_transition(OrderStatus(order.status), OrderStatus.PAID)
    order.status, order.updated_at = OrderStatus.PAID.value, now
    session.add(AuditLog(actor="customer", action="order_free", order_id=order.id))
    enqueue(session, GENERATE_REPORT, now=now, order_id=order.id)
    log.info("order_free", order_id=str(order.id))


def mark_paid(session: Session, payment: Payment, payment_id: str | None, now: dt.datetime) -> None:
    if payment.status != "paid":
        payment.status = "paid"
        payment.gateway_payment_id = payment_id
        payment.updated_at = now
    if payment.order_id is None:
        return
    order = session.scalars(
        select(Order).where(Order.id == payment.order_id).with_for_update()
    ).one()
    current = OrderStatus(order.status)
    if current is OrderStatus.PENDING_PAYMENT:
        check_transition(current, OrderStatus.PAID)
        order.status = OrderStatus.PAID.value
        order.updated_at = now
        session.add(AuditLog(actor="gateway", action="order_paid", order_id=order.id))
        # Same transaction as the status change: a paid order always gets its report job.
        enqueue(session, GENERATE_REPORT, now=now, order_id=order.id)
        log.info("order_paid", order_id=str(order.id))
    elif current in (OrderStatus.EXPIRED, OrderStatus.CANCELLED):
        # Money arrived for a closed order: keep the record and flag it for a manual refund.
        session.add(AuditLog(actor="gateway", action="paid_after_close", order_id=order.id))
        log.warning("paid_after_close", order_id=str(order.id), status=current.value)


def _locked_payment(session: Session, gateway: str, gateway_order_id: str) -> Payment | None:
    return session.scalars(
        select(Payment)
        .where(Payment.gateway == gateway, Payment.gateway_order_id == gateway_order_id)
        .with_for_update()
    ).one_or_none()


def confirm_checkout(
    session: Session,
    gateway: PaymentGateway,
    order_id: uuid.UUID,
    token: str,
    *,
    gateway_order_id: str,
    payment_id: str,
    signature: str,
    now: dt.datetime,
) -> OrderStatus:
    """Verify the browser's success response (signature) and mark the order paid."""
    if find_order(session, order_id, token) is None:
        raise _not_found()
    gateway.verify_checkout(gateway_order_id, payment_id, signature)
    payment = _locked_payment(session, gateway.name, gateway_order_id)
    if payment is None or payment.order_id != order_id:
        raise _not_found()
    mark_paid(session, payment, payment_id, now)
    order = session.get(Order, order_id)
    assert order is not None
    return OrderStatus(order.status)


class WebhookResult(BaseModel):
    outcome: str
    """processed | duplicate | ignored | unknown_order | amount_mismatch"""


def handle_webhook(
    session: Session, gateway: PaymentGateway, event: PaymentEvent, now: dt.datetime
) -> WebhookResult:
    """Apply a verified gateway event exactly once."""
    inserted = session.execute(
        insert(WebhookEvent)
        .values(gateway=gateway.name, event_id=event.event_id, received_at=now)
        .on_conflict_do_nothing()
        .returning(WebhookEvent.event_id)
    ).first()
    if inserted is None:
        return WebhookResult(outcome="duplicate")
    if event.kind is PaymentEventKind.IGNORED or event.gateway_order_id is None:
        return WebhookResult(outcome="ignored")
    payment = _locked_payment(session, gateway.name, event.gateway_order_id)
    if payment is None:
        log.warning("webhook_unknown_order", gateway=gateway.name)
        return WebhookResult(outcome="unknown_order")
    if event.kind is PaymentEventKind.REFUNDED:
        _refund(session, payment, event, now)
        return WebhookResult(outcome="processed")
    if event.kind is PaymentEventKind.FAILED:
        if payment.status == "created":
            payment.status = "failed"
            payment.updated_at = now
        log.info("payment_failed", order_id=str(payment.order_id))
        return WebhookResult(outcome="processed")
    if (event.amount, event.currency) != (payment.amount, payment.currency):
        log.error("payment_amount_mismatch", order_id=str(payment.order_id))
        return WebhookResult(outcome="amount_mismatch")
    mark_paid(session, payment, event.payment_id, now)
    return WebhookResult(outcome="processed")


def _refund(session: Session, payment: Payment, event: PaymentEvent, now: dt.datetime) -> None:
    """A refund made in the Razorpay dashboard: a full refund closes the order as refunded
    (no report is made or sent after it); a partial one is only recorded."""
    full = (event.amount or 0) >= payment.amount
    if payment.order_id is None:
        return
    order = session.scalars(
        select(Order).where(Order.id == payment.order_id).with_for_update()
    ).one()
    if not full:
        session.add(AuditLog(actor="gateway", action="partial_refund", order_id=order.id))
        log.info("partial_refund", order_id=str(order.id), amount=event.amount)
        return
    payment.status, payment.updated_at = "refunded", now
    current = OrderStatus(order.status)
    if current is not OrderStatus.REFUNDED:
        if OrderStatus.REFUNDED in TRANSITIONS[current]:
            order.status, order.updated_at = OrderStatus.REFUNDED.value, now
        session.add(AuditLog(actor="gateway", action="order_refunded", order_id=order.id))
        log.info("order_refunded", order_id=str(order.id))
