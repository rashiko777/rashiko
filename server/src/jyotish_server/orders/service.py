"""Creating orders and reading their status. Personal data is encrypted before it is stored."""

import datetime as dt
import hashlib
import hmac
import secrets
import uuid
from typing import Literal

import structlog
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from jyotish_engine.chrono import AmbiguousLocalTimeError, NonexistentLocalTimeError
from jyotish_engine.facts import BirthInput
from jyotish_server.db import AuditLog, Order, OrderContact, OrderSubject, Place
from jyotish_server.orders.catalog import Catalog, load_catalog
from jyotish_server.orders.requests import OrderRequest, PersonIn
from jyotish_server.orders.status import OrderStatus
from jyotish_server.privacy import BlindIndexer, Envelope

log = structlog.get_logger()


class OrderError(ValueError):
    """A request that cannot become an order; ``code`` is stable for the API and the website."""

    def __init__(self, code: str, message: str, **details: object) -> None:
        super().__init__(message)
        self.code = code
        self.details = details


class CreatedOrder(BaseModel):
    model_config = ConfigDict(frozen=True)

    order_id: uuid.UUID
    status_token: str
    """Secret for the customer's status link. Returned once; only its hash is stored."""
    status: OrderStatus
    amount: int
    currency: str


class OrderView(BaseModel):
    """What the status page may show: no personal data."""

    model_config = ConfigDict(frozen=True)

    order_id: uuid.UUID
    status: OrderStatus
    product_id: str
    product_name: str
    amount: int
    currency: str
    created_at: dt.datetime


def subject_context(order_id: uuid.UUID) -> str:
    return f"order_subject:{order_id}"


def partner_context(order_id: uuid.UUID) -> str:
    return f"order_partner:{order_id}"


def _person_data(person: PersonIn, place: Place) -> dict[str, object]:
    return {
        "name": person.name,
        "gender": person.gender,
        "birth_date": person.birth_date.isoformat(),
        "birth_time": person.birth_time.isoformat(),
        "time_unsure": person.time_unsure,
        "time_unknown": person.time_unknown,
        "fold": person.fold,
        "place": {
            "geonames_id": place.geonames_id,
            "label": place.label,
            "latitude": place.latitude,
            "longitude": place.longitude,
            "timezone": place.timezone,
        },
    }


def _checked_place(
    session: Session, person: PersonIn, now: dt.datetime, *, role: str | None = None
) -> Place:
    """The person's birth place, with their birth time checked there. Errors about the second
    person carry ``person="partner"`` so the website can show them in the right section."""
    extra = {"person": role} if role else {}
    place = session.get(Place, person.geonames_id)
    if place is None:
        raise OrderError("unknown_place", "Please choose the birth place from the list.", **extra)
    try:
        check_birth(person.birth_date, person.birth_time, person.fold, place, now)
    except OrderError as exc:
        raise OrderError(exc.code, str(exc), **exc.details, **extra) from exc
    return place


def contact_context(order_id: uuid.UUID) -> str:
    return f"order_contact:{order_id}"


def _token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def check_birth(
    birth_date: dt.date,
    birth_time: dt.time,
    fold: Literal[0, 1] | None,
    place: Place,
    now: dt.datetime,
) -> BirthInput:
    """The birth as engine input, or an :class:`OrderError` a customer can act on."""
    birth = BirthInput(
        local_date=birth_date,
        local_time=birth_time,
        latitude=place.latitude,
        longitude=place.longitude,
        timezone=place.timezone,
        fold=fold,
    )
    try:
        moment = birth.moment()
    except NonexistentLocalTimeError as exc:
        raise OrderError(
            "nonexistent_local_time",
            "This time did not exist on that date in that place (clocks moved forward). "
            "Please check the birth time.",
        ) from exc
    except AmbiguousLocalTimeError as exc:
        raise OrderError(
            "ambiguous_local_time",
            "This time happened twice on that date (clocks moved back). Please choose which one.",
            choices=[0, 1],
        ) from exc
    if moment.utc > now:
        raise OrderError("birth_in_future", "The birth date and time are in the future.")
    return birth


def create_order(
    session: Session,
    request: OrderRequest,
    *,
    catalog: Catalog,
    envelope: Envelope,
    indexer: BlindIndexer,
    profile_id: str,
    now: dt.datetime,
    allow_unreleased: bool = False,
) -> CreatedOrder:
    """Validate and store a new order awaiting payment. The caller commits the session."""
    product = catalog.orderable(request.product_id, allow_unreleased=allow_unreleased)
    if product is None:
        raise OrderError("product_unavailable", "This report is not available.")
    if product.amount > 0 and request.email is None:
        raise OrderError("email_required", "Please enter the email address for the report.")
    if product.people == 2 and request.partner is None:
        raise OrderError("partner_required", "This report needs the second person's details.")
    if product.people == 1 and request.partner is not None:
        raise OrderError("partner_not_allowed", "This report is about one person.")
    if request.time_unknown or (request.partner and request.partner.time_unknown):
        # Every report needs the birth time (the Lagna, houses and dashas depend on it). The
        # report code can still leave those out for a noon chart, but orders are not taken.
        raise OrderError(
            "time_required", "Please enter the birth time; the best time known will do."
        )
    place = _checked_place(session, request, now)
    partner_place = (
        _checked_place(session, request.partner, now, role="partner") if request.partner else None
    )

    order_id = uuid.uuid4()
    token = secrets.token_urlsafe(32)
    session.add(
        Order(
            id=order_id,
            status=OrderStatus.PENDING_PAYMENT.value,
            product_id=product.id,
            amount=product.amount,
            currency=catalog.currency,
            chart_style=request.chart_style.value,
            profile_id=profile_id,
            status_token_hash=_token_hash(token),
            created_at=now,
            updated_at=now,
            purge_after=now + dt.timedelta(days=catalog.retention_days),
        )
    )
    session.flush()  # the order row must exist before rows that reference it
    partner_ct = (
        envelope.seal_json(
            _person_data(request.partner, partner_place), context=partner_context(order_id)
        )
        if request.partner and partner_place
        else None
    )
    session.add(
        OrderSubject(
            order_id=order_id,
            ciphertext=envelope.seal_json(
                _person_data(request, place), context=subject_context(order_id)
            ),
            partner_ciphertext=partner_ct,
        )
    )
    if request.email is not None:  # the free site keeps no email address
        session.add(
            OrderContact(
                order_id=order_id,
                email_ct=envelope.seal(request.email.encode(), context=contact_context(order_id)),
                email_index=indexer.email(request.email),
            )
        )
    session.add(AuditLog(actor="customer", action="order_created", order_id=order_id))
    log.info("order_created", order_id=str(order_id), product_id=product.id)
    return CreatedOrder(
        order_id=order_id,
        status_token=token,
        status=OrderStatus.PENDING_PAYMENT,
        amount=product.amount,
        currency=catalog.currency,
    )


def find_order(
    session: Session, order_id: uuid.UUID, token: str, *, for_update: bool = False
) -> Order | None:
    """The order if ``token`` is its status secret, else None (unknown and wrong look the same)."""
    query = select(Order).where(Order.id == order_id)
    if for_update:
        query = query.with_for_update()
    order = session.scalars(query).one_or_none()
    expected = order.status_token_hash if order else _token_hash(secrets.token_urlsafe(32))
    if not hmac.compare_digest(expected, _token_hash(token)) or order is None:
        return None
    return order


def order_status(
    session: Session, order_id: uuid.UUID, token: str, catalog: Catalog | None = None
) -> OrderView | None:
    """What the customer's status page may show, if the token matches."""
    order = find_order(session, order_id, token)
    if order is None:
        return None
    product = (catalog or load_catalog()).get(order.product_id)
    return OrderView(
        order_id=order.id,
        status=OrderStatus(order.status),
        product_id=order.product_id,
        product_name=product.name if product else "report",
        amount=order.amount,
        currency=order.currency,
        created_at=order.created_at,
    )
