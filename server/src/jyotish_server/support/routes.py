"""Order support API (admins only).

Lists show no personal data; an order's page decrypts its people and email address, and every
such view is written to the audit log (by admin session, never by address).
"""

import datetime as dt
import uuid
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import String, select

from jyotish_server.admin_auth import Admin
from jyotish_server.api.deps import Db, Svc, admin_write, current_admin
from jyotish_server.db import (
    AuditLog,
    DeliveryAttempt,
    Job,
    Order,
    OrderContact,
    OrderSubject,
    Payment,
    ReportFile,
)
from jyotish_server.fulfilment import GENERATE_REPORT, RESEND_REPORT, read_report
from jyotish_server.jobs import enqueue
from jyotish_server.orders import (
    OrderStatus,
    check_transition,
    contact_context,
    partner_context,
    subject_context,
)

router = APIRouter(prefix="/api/admin/orders", dependencies=[Depends(current_admin)])
CurrentAdmin = Annotated[Admin, Depends(current_admin)]
Writer = Annotated[Admin, Depends(admin_write)]

_TEXT = String()

STUCK_AFTER = dt.timedelta(minutes=30)
"""A paid order still without a delivered report after this long needs a look."""


class OrderRow(BaseModel):
    id: uuid.UUID
    reference: str
    created_at: dt.datetime
    product: str
    amount: int
    currency: str
    status: str
    attention: str | None
    """Why someone should look at it, or None."""


class PersonOut(BaseModel):
    role: str
    name: str
    birth: str
    place: str
    time_unsure: bool
    time_unknown: bool = False


class OrderDetail(BaseModel):
    order: OrderRow
    email: str
    chart_style: str
    people: list[PersonOut]
    payments: list[dict[str, Any]]
    report: dict[str, Any] | None
    deliveries: list[dict[str, Any]]
    jobs: list[dict[str, Any]]
    history: list[dict[str, Any]]
    can_retry: bool
    can_resend: bool


def _actor(admin: Admin) -> str:
    return f"admin:{str(admin.session_id)[:8]}"


def _attention(order: Order, now: dt.datetime, *, money_taken: bool = False) -> str | None:
    state = OrderStatus(order.status)
    if money_taken and state in (OrderStatus.EXPIRED, OrderStatus.CANCELLED):
        return "paid after the order closed: refund it in the Razorpay dashboard"
    if state is OrderStatus.FAILED:
        return "failed: retry, or contact the customer"
    if state in (OrderStatus.PAID, OrderStatus.GENERATING) and now - order.updated_at > STUCK_AFTER:
        return f"paid but not delivered after {int(STUCK_AFTER.total_seconds() // 60)} minutes"
    return None


def _row(svc: Svc, order: Order, *, money_taken: bool = False) -> OrderRow:
    product = svc.catalog.get(order.product_id)
    return OrderRow(
        id=order.id,
        reference=str(order.id)[:8].upper(),
        created_at=order.created_at,
        product=product.name if product else order.product_id,
        amount=order.amount,
        currency=order.currency,
        status=order.status,
        attention=_attention(order, svc.clock(), money_taken=money_taken),
    )


def _order(db: Db, order_id: uuid.UUID) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
    return order


@router.get("")
def list_orders(
    svc: Svc,
    db: Db,
    q: Annotated[str | None, Query(max_length=200)] = None,
    state: Annotated[
        Literal[
            "all",
            "attention",
            "pending_payment",
            "paid",
            "generating",
            "delivered",
            "failed",
            "expired",
            "cancelled",
        ],
        Query(alias="status"),
    ] = "all",
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[OrderRow]:
    """Newest first. ``q`` is an order reference (first characters of its id) or an email
    address (matched through its blind index, never stored or logged in clear)."""
    query = select(Order).order_by(Order.created_at.desc())
    text = (q or "").strip()
    if "@" in text:
        query = query.join(OrderContact, OrderContact.order_id == Order.id).where(
            OrderContact.email_index == svc.indexer.email(text)
        )
    elif text:
        query = query.where(Order.id.cast(type_=_TEXT).ilike(f"{text.lower()}%"))
    if state not in ("all", "attention"):
        query = query.where(Order.status == state)
    orders = list(db.scalars(query.limit(limit if state != "attention" else 1000)))
    paid = set(
        db.scalars(
            select(Payment.order_id).where(
                Payment.order_id.in_([o.id for o in orders]), Payment.status == "paid"
            )
        )
    )
    rows = [_row(svc, o, money_taken=o.id in paid) for o in orders]
    if state == "attention":
        rows = [r for r in rows if r.attention][:limit]
    return rows


@router.get("/{order_id}")
def get_order(svc: Svc, db: Db, order_id: uuid.UUID, admin: CurrentAdmin) -> OrderDetail:
    order = _order(db, order_id)
    contact = db.get(OrderContact, order.id)
    subject = db.get(OrderSubject, order.id)
    people: list[PersonOut] = []
    if subject is not None:
        blobs = [("Person", subject.ciphertext, subject_context(order.id))]
        if subject.partner_ciphertext is not None:
            blobs = [("Groom", subject.ciphertext, subject_context(order.id)),
                     ("Bride", subject.partner_ciphertext, partner_context(order.id))]  # fmt: skip
        for role, blob, context in blobs:
            data = svc.envelope.open_json(blob, context=context)
            people.append(
                PersonOut(
                    role=role,
                    name=data["name"],
                    birth=f"{data['birth_date']} {data['birth_time']}",
                    place=data["place"]["label"],
                    time_unsure=data["time_unsure"],
                    time_unknown=data.get("time_unknown", False),
                )
            )
    email = (
        svc.envelope.open(contact.email_ct, context=contact_context(order.id)).decode()
        if contact else ""
    )  # fmt: skip
    report = db.get(ReportFile, order.id)
    state = OrderStatus(order.status)
    payments = list(db.scalars(select(Payment).where(Payment.order_id == order.id)))
    detail = OrderDetail(
        order=_row(svc, order, money_taken=any(p.status == "paid" for p in payments)),
        email=email,
        chart_style=order.chart_style,
        people=people,
        payments=[
            {
                "gateway": p.gateway,
                "gateway_order_id": p.gateway_order_id,
                "gateway_payment_id": p.gateway_payment_id,
                "status": p.status,
                "amount": p.amount,
                "at": p.updated_at.isoformat(),
            }
            for p in payments
        ],
        report=None
        if report is None
        else {
            "size": report.size,
            "created_at": report.created_at.isoformat(),
            "rule_set_version": report.rule_set_version,
        },
        deliveries=[
            {"status": d.status, "backend": d.backend, "error": d.error, "at": d.at.isoformat()}
            for d in db.scalars(
                select(DeliveryAttempt)
                .where(DeliveryAttempt.order_id == order.id)
                .order_by(DeliveryAttempt.at)
            )
        ],
        jobs=[
            {
                "kind": j.kind,
                "status": j.status,
                "attempts": j.attempts,
                "last_error": (j.last_error or "")[:300] or None,
            }
            for j in db.scalars(select(Job).where(Job.order_id == order.id))
        ],
        history=[
            {"at": a.at.isoformat(), "actor": a.actor, "action": a.action}
            for a in db.scalars(
                select(AuditLog).where(AuditLog.order_id == order.id).order_by(AuditLog.id)
            )
        ],
        can_retry=state is OrderStatus.FAILED,
        can_resend=report is not None and state in (OrderStatus.DELIVERED, OrderStatus.FAILED),
    )
    # Recorded after reading the history, so a view does not list itself.
    db.add(AuditLog(actor=_actor(admin), action="order_viewed", order_id=order.id))
    return detail


@router.post("/{order_id}/retry")
def retry(svc: Svc, db: Db, order_id: uuid.UUID, admin: Writer) -> dict[str, str]:
    """Make the report again for a failed order (then it is delivered as usual)."""
    order = _order(db, order_id)
    try:
        check_transition(OrderStatus(order.status), OrderStatus.GENERATING)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, "only failed orders can be retried") from exc
    enqueue(db, GENERATE_REPORT, now=svc.clock(), order_id=order.id)
    db.add(AuditLog(actor=_actor(admin), action="retry_requested", order_id=order.id))
    return {"status": "queued"}


@router.post("/{order_id}/resend")
def resend(svc: Svc, db: Db, order_id: uuid.UUID, admin: Writer) -> dict[str, str]:
    """Email the existing report to the order's address again."""
    order = _order(db, order_id)
    if db.get(ReportFile, order.id) is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "this order has no report yet")
    enqueue(db, RESEND_REPORT, now=svc.clock(), order_id=order.id)
    db.add(AuditLog(actor=_actor(admin), action="resend_requested", order_id=order.id))
    return {"status": "queued"}


@router.get(
    "/{order_id}/report",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def download(svc: Svc, db: Db, order_id: uuid.UUID, admin: CurrentAdmin) -> Response:
    order = _order(db, order_id)
    try:
        pdf = read_report(db, svc.envelope, svc.blobs, order.id)
    except LookupError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "this order has no report yet") from None
    db.add(AuditLog(actor=_actor(admin), action="report_downloaded", order_id=order.id))
    reference = str(order.id)[:8].lower()
    return Response(
        pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{order.product_id}-{reference}.pdf"',
            "Cache-Control": "no-store",
        },
    )
