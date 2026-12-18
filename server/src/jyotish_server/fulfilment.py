"""Fulfilment jobs: turn a paid order into an encrypted report file.

``generate_report`` runs in the worker. Everything it writes to the database commits together
with the job's completion; the PDF is written to the blob store under a key fixed per order, so a
retry overwrites the same file instead of leaving orphans.
"""

import datetime as dt
import hashlib
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import structlog
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.facts import BirthInput, build_chart_facts
from jyotish_engine.profile import load_profile
from jyotish_interpret.chart import ChartView
from jyotish_interpret.findings import find
from jyotish_interpret.rules import RuleSet
from jyotish_server.db import (
    AuditLog,
    ChartSnapshot,
    DeliveryAttempt,
    Job,
    Order,
    OrderContact,
    OrderSubject,
    ReportFile,
)
from jyotish_server.delivery import Attachment, Email, EmailSender, MailSettings
from jyotish_server.delivery.templates import render as render_template
from jyotish_server.file_names import report_filename
from jyotish_server.jobs import JobKind, enqueue
from jyotish_server.orders import (
    Catalog,
    OrderStatus,
    check_transition,
    contact_context,
    partner_context,
    subject_context,
)
from jyotish_server.privacy import Envelope
from jyotish_server.reports import (
    ChartStyleChoice,
    KundliConfig,
    PdfRenderer,
    ReportSubject,
    brihat_config,
    build_kundli_context,
    build_life_context,
    build_milan_context,
    focused_configs,
    render_kundli_html,
    render_life_html,
    render_milan_html,
)
from jyotish_server.storage import BlobStore

log = structlog.get_logger()

GENERATE_REPORT = "generate_report"
DELIVER_REPORT = "deliver_report"
RESEND_REPORT = "resend_report"
CLOSED = frozenset({OrderStatus.REFUNDED, OrderStatus.CANCELLED, OrderStatus.EXPIRED})
"""Orders that get no report (or no further email)."""
LIFE_REPORTS: dict[str, Callable[[], KundliConfig] | None] = {
    "janma-kundli": None,  # the service's own Kundli config
    "brihat-kundli": brihat_config,
}
"""Reports with readings, and their Kundli pages' config (None: the service's own). The
product's name is the report's title."""
"""Support sends an existing report again (the order's status does not change)."""


class DailyLimitReachedError(RuntimeError):
    """The production email cap is reached; the job retries later."""


def snapshot_context(order_id: uuid.UUID) -> str:
    return f"chart_snapshot:{order_id}"


def report_context(order_id: uuid.UUID) -> str:
    return f"report_file:{order_id}"


def report_blob_key(order_id: uuid.UUID) -> str:
    return f"reports/{order_id}.pdf.enc"


@dataclass(frozen=True)
class Fulfilment:
    envelope: Envelope
    blobs: BlobStore
    ephemeris: Ephemeris
    renderer: PdfRenderer
    kundli: KundliConfig
    rule_sets: Callable[[Session], RuleSet]
    """The active rule release (ADR-0014); tests pass the repository rules."""
    catalog: Catalog
    sender: EmailSender
    mail: MailSettings
    clock: Callable[[], dt.datetime]

    def kinds(self) -> dict[str, JobKind]:
        return {
            GENERATE_REPORT: JobKind(self.generate_report, on_give_up=self.report_failed),
            DELIVER_REPORT: JobKind(self.deliver_report, on_give_up=self.delivery_failed),
            RESEND_REPORT: JobKind(self.resend_report, on_give_up=self.resend_failed),
        }

    def _locked_order(self, session: Session, job: Job) -> Order:
        if job.order_id is None:
            raise ValueError("report job without an order")
        return session.scalars(
            select(Order).where(Order.id == job.order_id).with_for_update()
        ).one()

    def generate_report(self, session: Session, job: Job) -> None:
        order = self._locked_order(session, job)
        current = OrderStatus(order.status)
        if current in CLOSED:
            log.info("report_skipped", order_id=str(order.id), status=current.value)
            return  # refunded (or closed) before its turn: nothing to make
        if current is not OrderStatus.GENERATING:  # GENERATING again = retry after a crash
            check_transition(current, OrderStatus.GENERATING)
        now = self.clock()
        order.status, order.updated_at = OrderStatus.GENERATING.value, now

        subject_row = session.get(OrderSubject, order.id)
        if subject_row is None:
            raise LookupError("order has no subject")
        subject = self.envelope.open_json(subject_row.ciphertext, context=subject_context(order.id))
        profile = load_profile(order.profile_id)
        facts = build_chart_facts(
            _birth(subject),
            profile,
            self.ephemeris,
            as_of=now,
            with_transits=True,
            varshaphal_years=10,  # the most any report shows (the Comprehensive)
        )
        session.merge(
            ChartSnapshot(
                order_id=order.id,
                schema_version=facts.schema_version,
                engine_version=facts.engine_version,
                ciphertext=self.envelope.seal(
                    facts.model_dump_json().encode(), context=snapshot_context(order.id)
                ),
                created_at=now,
            )
        )
        subject_for_report = _report_subject(subject)
        style = ChartStyleChoice(order.chart_style)
        product = self.catalog.get(order.product_id)
        rule_set_version: str | None = None
        if product is not None and product.report == "kundli-milan":
            if subject_row.partner_ciphertext is None:
                raise LookupError("matching order without a second person")
            partner = self.envelope.open_json(
                subject_row.partner_ciphertext, context=partner_context(order.id)
            )
            partner_facts = build_chart_facts(_birth(partner), profile, self.ephemeris, as_of=now)
            rule_set = self.rule_sets(session)
            rule_set_version = rule_set.version
            html = render_milan_html(
                build_milan_context(
                    (subject_for_report, facts, find(rule_set, ChartView.from_facts(facts))),
                    (
                        _report_subject(partner),
                        partner_facts,
                        find(rule_set, ChartView.from_facts(partner_facts)),
                    ),
                    self.kundli,
                    chart_style=style,
                    generated_at=now,
                )
            )
        elif product is not None and (
            product.report in LIFE_REPORTS or product.report in focused_configs()
        ):
            focus = focused_configs().get(product.report or "")
            active = self.rule_sets(session)  # the active release: Studio edits included
            findings = find(
                active,
                ChartView.from_facts(facts),
                lagna_known=not subject_for_report.time_unknown,
            )
            rule_set_version = findings.rule_set_version
            config = LIFE_REPORTS.get(product.report or "")
            html = render_life_html(
                build_life_context(
                    facts,
                    subject_for_report,
                    findings,
                    focus.kundli_config() if focus else config() if config else self.kundli,
                    chart_style=style,
                    generated_at=now,
                    title=product.name,
                    period_texts=active.texts,
                    focus=focus,
                )
            )
        else:
            html = render_kundli_html(
                build_kundli_context(
                    facts, subject_for_report, self.kundli, chart_style=style, generated_at=now
                )
            )
        pdf = self.renderer.render(html)
        key = report_blob_key(order.id)
        self.blobs.put(key, self.envelope.seal(pdf, context=report_context(order.id)))
        session.merge(
            ReportFile(
                order_id=order.id,
                blob_key=key,
                sha256=hashlib.sha256(pdf).hexdigest(),
                size=len(pdf),
                rule_set_version=rule_set_version,
                created_at=now,
            )
        )
        session.add(AuditLog(actor="worker", action="report_generated", order_id=order.id))
        enqueue(session, DELIVER_REPORT, now=now, order_id=order.id)
        log.info("report_generated", order_id=str(order.id), pdf_bytes=len(pdf))

    def _give_up(self, session: Session, job: Job, action: str) -> None:
        order = self._locked_order(session, job)
        current = OrderStatus(order.status)
        if current is not OrderStatus.FAILED:
            check_transition(current, OrderStatus.FAILED)
            order.status, order.updated_at = OrderStatus.FAILED.value, self.clock()
        session.add(AuditLog(actor="worker", action=action, order_id=order.id))
        log.error(action, order_id=str(order.id))

    def report_failed(self, session: Session, job: Job) -> None:
        """Last generation attempt failed: mark the order failed so it is noticed and handled."""
        self._give_up(session, job, "report_failed")

    def delivery_failed(self, session: Session, job: Job) -> None:
        session.add(
            DeliveryAttempt(
                order_id=job.order_id,
                channel="email",
                backend=self.sender.name,
                status="failed",
                error=(job.last_error or "")[:255],
                at=self.clock(),
            )
        )
        self._give_up(session, job, "delivery_failed")

    def deliver_report(self, session: Session, job: Job) -> None:
        order = self._locked_order(session, job)
        if order.status == OrderStatus.DELIVERED:
            return  # already delivered (duplicate job): never send twice on purpose
        if OrderStatus(order.status) in CLOSED:
            return  # refunded meanwhile: do not send
        check_transition(OrderStatus(order.status), OrderStatus.DELIVERED)
        now = self.clock()
        if session.get(OrderContact, order.id) is not None:
            self._check_daily_limit(session, now)
            self._send(session, order, now)
        # else: a free order with no email: the report is downloaded from the order's page
        order.status, order.updated_at = OrderStatus.DELIVERED.value, now
        session.add(AuditLog(actor="worker", action="report_delivered", order_id=order.id))
        log.info("report_delivered", order_id=str(order.id), backend=self.sender.name)

    def resend_report(self, session: Session, job: Job) -> None:
        """Support asked to send the existing report again (the status does not change)."""
        order = self._locked_order(session, job)
        now = self.clock()
        self._check_daily_limit(session, now)
        self._send(session, order, now)
        session.add(AuditLog(actor="worker", action="report_resent", order_id=order.id))
        log.info("report_resent", order_id=str(order.id), backend=self.sender.name)

    def resend_failed(self, session: Session, job: Job) -> None:
        session.add(
            DeliveryAttempt(
                order_id=job.order_id,
                channel="email",
                backend=self.sender.name,
                status="failed",
                error=(job.last_error or "")[:255],
                at=self.clock(),
            )
        )
        session.add(AuditLog(actor="worker", action="resend_failed", order_id=job.order_id))

    def report_filename(self, session: Session, order: Order) -> str:
        return order_filename(session, self.envelope, order, self.catalog)

    def _check_daily_limit(self, session: Session, now: dt.datetime) -> None:
        if self.mail.daily_limit is not None:
            sent_today = session.scalar(
                select(func.count())
                .select_from(DeliveryAttempt)
                .where(
                    DeliveryAttempt.status == "sent",
                    DeliveryAttempt.at > now - dt.timedelta(days=1),
                )
            )
            if (sent_today or 0) >= self.mail.daily_limit:
                raise DailyLimitReachedError("daily email limit reached")

    def _send(self, session: Session, order: Order, now: dt.datetime) -> None:
        """Email the stored report to the order's address and record the attempt."""
        contact = session.get(OrderContact, order.id)
        subject_row = session.get(OrderSubject, order.id)
        if contact is None or subject_row is None:
            raise LookupError("order has no contact or subject")
        address = self.envelope.open(contact.email_ct, context=contact_context(order.id)).decode()
        subject = self.envelope.open_json(subject_row.ciphertext, context=subject_context(order.id))
        product = self.catalog.get(order.product_id)
        product_name = product.name if product else self.kundli.title
        reference = str(order.id)[:8].upper()
        values = {
            "name": subject["name"].split()[0],
            "product": product_name,
            "reference": reference,
            "retention_days": self.catalog.retention_days,
            "delete_url": f"{self.mail.public_base_url.rstrip('/')}/delete-my-data",
            "brand": self.mail.brand,
        }
        filename = self.report_filename(session, order)
        email = Email(
            to=address,
            subject=f"Your {product_name} is ready",
            text=render_template("report_ready.txt.j2", **values),
            html=render_template("report_ready.html.j2", **values),
            attachments=(Attachment(filename, self.read_report(session, order.id)),),
        )
        message_id = self.sender.send(email, self.mail.sender_address)
        session.add(
            DeliveryAttempt(
                order_id=order.id,
                channel="email",
                backend=self.sender.name,
                status="sent",
                message_id=message_id,
                at=now,
            )
        )

    def read_report(self, session: Session, order_id: uuid.UUID) -> bytes:
        """The decrypted PDF, checked against its recorded hash."""
        return read_report(session, self.envelope, self.blobs, order_id)


def read_report(
    session: Session, envelope: Envelope, blobs: BlobStore, order_id: uuid.UUID
) -> bytes:
    """An order's decrypted PDF, checked against its recorded hash (LookupError if none yet)."""
    row = session.get(ReportFile, order_id)
    if row is None:
        raise LookupError("no report for this order")
    pdf = envelope.open(blobs.get(row.blob_key), context=report_context(order_id))
    if hashlib.sha256(pdf).hexdigest() != row.sha256:
        raise ValueError("report file does not match its recorded hash")
    return pdf


def _birth(person: dict[str, Any]) -> BirthInput:
    """A stored (decrypted) person as engine input."""
    place = person["place"]
    return BirthInput(
        local_date=dt.date.fromisoformat(person["birth_date"]),
        local_time=dt.time.fromisoformat(person["birth_time"]),  # noon if not known
        latitude=place["latitude"],
        longitude=place["longitude"],
        timezone=place["timezone"],
        fold=person["fold"],
    )


def order_filename(session: Session, envelope: Envelope, order: Order, catalog: Catalog) -> str:
    """The report's file name: the given name (both, for a matching), then the report's name."""
    row = session.get(OrderSubject, order.id)
    names = []
    if row is not None:
        names.append(envelope.open_json(row.ciphertext, context=subject_context(order.id))["name"])
        if row.partner_ciphertext is not None:
            context = partner_context(order.id)
            names.append(envelope.open_json(row.partner_ciphertext, context=context)["name"])
    product = catalog.get(order.product_id)
    return report_filename(names, product.name if product else "Report")


def _report_subject(person: dict[str, Any]) -> ReportSubject:
    return ReportSubject(
        name=person["name"],
        place=person["place"]["label"],
        time_unsure=person["time_unsure"],
        time_unknown=person.get("time_unknown", False),
    )
