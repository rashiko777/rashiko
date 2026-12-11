"""Deleting personal data: on the customer's request, after the retention period, and for
orders that were never paid (architecture §7).

* :meth:`Erasure.request_deletion` answers the same way whether or not we hold data for an address
  (no way to discover customers), emails a single-use link only to existing customers, and sends
  at most one link per address every few minutes.
* :meth:`Erasure.confirm_deletion` erases every order of that address.
* :meth:`Erasure.maintenance` runs hourly in the worker: expires unpaid orders and erases orders
  past their ``purge_after``.

Erasing an order removes its encrypted subject, contact, chart snapshot, report row and the PDF
blob. Payment rows survive for accounting with the order link cleared (they hold no personal
data); the audit log keeps only order ids and actions.
"""

import datetime as dt
import hashlib
import hmac
import secrets
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Final

import structlog
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from jyotish_server import analytics
from jyotish_server.db import (
    AuditLog,
    DeletionRequest,
    Job,
    Order,
    OrderContact,
    RateLimitWindow,
    ReportFile,
)
from jyotish_server.delivery import Email, EmailSender, MailSettings
from jyotish_server.delivery.templates import render as render_template
from jyotish_server.jobs import JobKind, enqueue
from jyotish_server.orders import Catalog, OrderStatus
from jyotish_server.privacy import BlindIndexer, Envelope
from jyotish_server.storage import BlobStore

log = structlog.get_logger()

SEND_DELETION_LINK: Final = "send_deletion_link"
MAINTENANCE: Final = "maintenance"
MAINTENANCE_INTERVAL: Final = dt.timedelta(hours=1)
LINK_VALID: Final = dt.timedelta(hours=24)
RESEND_THROTTLE: Final = dt.timedelta(minutes=10)


def _hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def link_context(request_id: uuid.UUID) -> str:
    return f"deletion_request:{request_id}"


@dataclass(frozen=True)
class Erasure:
    envelope: Envelope
    indexer: BlindIndexer
    blobs: BlobStore
    sender: EmailSender
    mail: MailSettings
    catalog: Catalog
    clock: Callable[[], dt.datetime]

    def kinds(self) -> dict[str, JobKind]:
        return {
            SEND_DELETION_LINK: JobKind(self.send_deletion_link),
            MAINTENANCE: JobKind(self.maintenance, on_give_up=self._reschedule_maintenance),
        }

    # ----------------------------------------------------------------- customer request

    def request_deletion(self, session: Session, email: str) -> None:
        """Start a deletion. Says nothing about whether data exists (the caller always answers
        the same way)."""
        now = self.clock()
        index = self.indexer.email(email)
        has_orders = session.scalar(
            select(OrderContact.order_id).where(OrderContact.email_index == index).limit(1)
        )
        if has_orders is None:
            log.info("deletion_requested_no_data")
            return
        recent = session.scalar(
            select(DeletionRequest.id)
            .where(
                DeletionRequest.email_index == index,
                DeletionRequest.completed_at.is_(None),
                DeletionRequest.created_at > now - RESEND_THROTTLE,
            )
            .limit(1)
        )
        if recent is not None:
            log.info("deletion_request_throttled")
            return
        request_id, token = uuid.uuid4(), secrets.token_urlsafe(32)
        session.add(
            DeletionRequest(
                id=request_id,
                email_index=index,
                link_ct=self.envelope.seal_json(
                    {"email": email, "token": token}, context=link_context(request_id)
                ),
                token_hash=_hash(token),
                created_at=now,
                expires_at=now + LINK_VALID,
            )
        )
        enqueue(session, SEND_DELETION_LINK, now=now, ref_id=request_id)
        log.info("deletion_requested", request_id=str(request_id))

    def send_deletion_link(self, session: Session, job: Job) -> None:
        request = session.get(DeletionRequest, job.ref_id, with_for_update=True)
        if request is None or request.link_ct is None:
            return  # erased meanwhile, or already sent
        secret = self.envelope.open_json(request.link_ct, context=link_context(request.id))
        base = self.mail.public_base_url.rstrip("/")
        # The secret goes in the URL fragment (#…), which browsers never send to servers.
        link = f"{base}/delete-my-data/confirm#{request.id}.{secret['token']}"
        values = {
            "link": link,
            "valid_hours": int(LINK_VALID.total_seconds() // 3600),
            "brand": self.mail.brand,
        }
        self.sender.send(
            Email(
                to=secret["email"],
                subject="Confirm deletion of your data",
                text=render_template("deletion_link.txt.j2", **values),
                html=render_template("deletion_link.html.j2", **values),
            ),
            self.mail.sender_address,
        )
        request.link_ct = None  # the address and secret are no longer needed
        log.info("deletion_link_sent", request_id=str(request.id))

    def confirm_deletion(self, session: Session, request_id: uuid.UUID, token: str) -> int | None:
        """Erase every order of the requesting address. None if the link is wrong or expired."""
        now = self.clock()
        request = session.get(DeletionRequest, request_id, with_for_update=True)
        expected = request.token_hash if request else _hash(secrets.token_urlsafe(32))
        if request is None or not hmac.compare_digest(expected, _hash(token)):
            return None
        if request.completed_at is not None:
            return request.deleted_orders  # clicking the link twice is fine
        if request.expires_at <= now:
            return None
        order_ids = session.scalars(
            select(OrderContact.order_id).where(OrderContact.email_index == request.email_index)
        ).all()
        count = self.erase_orders(session, order_ids, reason="customer_request")
        request.completed_at, request.deleted_orders, request.link_ct = now, count, None
        log.info("deletion_completed", request_id=str(request.id), orders=count)
        return count

    # ----------------------------------------------------------------- erasing

    def erase_orders(self, session: Session, order_ids: Iterable[uuid.UUID], *, reason: str) -> int:
        """Delete orders and everything personal attached to them. Files go first, so a failed
        transaction can leave rows (retried later) but never an unreferenced file."""
        ids = list(order_ids)
        if not ids:
            return 0
        for report in session.scalars(select(ReportFile).where(ReportFile.order_id.in_(ids))):
            self.blobs.delete(report.blob_key)
        session.execute(delete(Order).where(Order.id.in_(ids)))
        session.add_all(
            AuditLog(actor="system", action=f"erased:{reason}", order_id=order_id)
            for order_id in ids
        )
        return len(ids)

    # ----------------------------------------------------------------- scheduled upkeep

    def maintenance(self, session: Session, job: Job) -> None:
        now = self.clock()
        expired = (
            session.execute(
                update(Order)
                .where(
                    Order.status == OrderStatus.PENDING_PAYMENT.value,
                    Order.created_at < now - dt.timedelta(hours=self.catalog.unpaid_expiry_hours),
                )
                .values(
                    status=OrderStatus.EXPIRED.value,
                    updated_at=now,
                    purge_after=now + dt.timedelta(days=self.catalog.expired_retention_days),
                )
                .returning(Order.id)
            )
            .scalars()
            .all()
        )
        due = session.scalars(select(Order.id).where(Order.purge_after <= now)).all()
        erased = self.erase_orders(session, due, reason="retention")
        analytics.purge(session, now)
        session.execute(
            delete(DeletionRequest).where(
                DeletionRequest.created_at < now - dt.timedelta(days=self.catalog.retention_days)
            )
        )
        session.execute(
            update(DeletionRequest)
            .where(DeletionRequest.expires_at <= now, DeletionRequest.link_ct.is_not(None))
            .values(link_ct=None)
        )
        session.execute(  # rate-limit counters older than the longest window are useless
            delete(RateLimitWindow).where(RateLimitWindow.window_start < now - dt.timedelta(days=1))
        )
        log.info("maintenance_done", expired=len(expired), erased=erased)
        self._reschedule_maintenance(session, job)

    def _reschedule_maintenance(self, session: Session, _job: Job | None = None) -> None:
        now = self.clock()
        enqueue(session, MAINTENANCE, now=now, run_after=now + MAINTENANCE_INTERVAL)

    def ensure_maintenance_scheduled(self, session: Session) -> None:
        """Called when a worker starts: make sure exactly one maintenance job is pending."""
        pending = session.scalar(
            select(Job.id).where(Job.kind == MAINTENANCE, Job.status.in_(("queued", "running")))
        )
        if pending is None:
            enqueue(session, MAINTENANCE, now=self.clock())
