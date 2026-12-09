"""Payment reconciliation: the safety net for lost confirmations.

Normally a payment is confirmed twice over: by the customer's browser and by Razorpay's webhook.
If both are lost (tab closed, webhook not delivered), the order would stay unpaid although the
money was taken. Every few minutes this job asks the gateway about recent unconfirmed payments
and marks the paid ones, exactly as a webhook would (idempotent; amount checked).
"""

import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

import structlog
from sqlalchemy import select
from sqlalchemy.orm import Session

from jyotish_server.db import AuditLog, Job, Payment
from jyotish_server.jobs import JobKind, enqueue
from jyotish_server.payments.gateway import GatewayError, PaymentGateway
from jyotish_server.payments.service import mark_paid

log = structlog.get_logger()

RECONCILE_PAYMENTS: Final = "reconcile_payments"
INTERVAL: Final = dt.timedelta(minutes=10)
GRACE: Final = dt.timedelta(minutes=5)
"""Give the browser and the webhook this long before asking."""
LOOKBACK: Final = dt.timedelta(days=3)
BATCH: Final = 50


@dataclass(frozen=True)
class Reconciler:
    gateway: PaymentGateway
    clock: Callable[[], dt.datetime]

    def kinds(self) -> dict[str, JobKind]:
        return {RECONCILE_PAYMENTS: JobKind(self.reconcile, on_give_up=self._reschedule)}

    def reconcile(self, session: Session, job: Job) -> None:
        now = self.clock()
        stale = session.scalars(
            select(Payment)
            .where(
                Payment.gateway == self.gateway.name,
                Payment.status == "created",
                Payment.created_at < now - GRACE,
                Payment.created_at > now - LOOKBACK,
            )
            .order_by(Payment.created_at)
            .limit(BATCH)
            .with_for_update(skip_locked=True)
        ).all()
        found = 0
        for payment in stale:
            try:
                captured = self.gateway.find_captured_payment(payment.gateway_order_id)
            except GatewayError as exc:
                log.warning("reconcile_lookup_failed", reason=str(exc))
                continue
            if captured is None:
                continue
            if (captured.amount, captured.currency) != (payment.amount, payment.currency):
                log.error("reconcile_amount_mismatch", order_id=str(payment.order_id))
                continue
            mark_paid(session, payment, captured.payment_id, now)
            session.add(AuditLog(actor="reconciler", action="payment_reconciled",
                                 order_id=payment.order_id))  # fmt: skip
            found += 1
        log.info("payments_reconciled", checked=len(stale), found=found)
        self._reschedule(session, job)

    def _reschedule(self, session: Session, _job: Job | None = None) -> None:
        now = self.clock()
        enqueue(session, RECONCILE_PAYMENTS, now=now, run_after=now + INTERVAL)

    def ensure_scheduled(self, session: Session) -> None:
        pending = session.scalar(
            select(Job.id)
            .where(Job.kind == RECONCILE_PAYMENTS, Job.status.in_(("queued", "running")))
            .limit(1)
        )
        if pending is None:
            enqueue(session, RECONCILE_PAYMENTS, now=self.clock())
