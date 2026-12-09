"""Shared API dependencies: services built once, a transaction per request, the admin guard."""

import datetime as dt
from collections.abc import Callable, Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from jyotish_engine.ephemeris.swiss import SwissEphemeris
from jyotish_engine.profile import load_profile
from jyotish_server.admin_auth import COOKIE, Admin, AdminAuth
from jyotish_server.erasure import Erasure
from jyotish_server.orders import Catalog
from jyotish_server.payments import PaymentGateway
from jyotish_server.reports.render import PdfRenderer, WeasyPrintRenderer
from jyotish_server.settings import Settings
from jyotish_server.studio.store import ActiveRuleSet

ADMIN_WRITE_HEADER = "X-Rashiko-Admin"


class Services:
    """Everything request handlers need, built once at startup (and replaced in tests)."""

    def __init__(self, settings: Settings, engine: Engine, catalog: Catalog) -> None:
        load_profile(settings.calculation_profile)  # fail at startup, not on the first order
        self.settings = settings
        self.engine = engine
        # Pre-launch (ORDERS_OPEN=false): every tier shows as coming and nothing can be ordered.
        # Free site (FREE_ORDERS=true): no payment, no email, the report is downloaded.
        if not settings.orders_open:
            catalog = catalog.closed()
        elif settings.free_orders:
            catalog = catalog.free()
        self.catalog = catalog
        self.envelope = settings.envelope()
        self.indexer = settings.blind_indexer()
        self.gateway: PaymentGateway = settings.payment_gateway_adapter()
        self.ephemeris = SwissEphemeris(settings.jyotish_ephe_path)
        self.profile = load_profile(settings.calculation_profile)
        self.admin_auth = AdminAuth(
            admins=frozenset(settings.admin_emails),
            envelope=self.envelope,
            indexer=self.indexer,
            sender=settings.email_sender(),
            mail=settings.mail(),
            clock=lambda: self.clock(),
        )
        self.rule_sets = ActiveRuleSet()
        self.blobs = settings.blob_store(engine)
        from jyotish_server.api.ratelimit import LIMITS, Limit

        self.limits: dict[str, tuple[Limit, ...]] = dict(LIMITS)
        """Rate limits per public action (tests may tighten them)."""
        self.renderer: PdfRenderer = WeasyPrintRenderer()
        """Free-preview PDFs (reports themselves are made by the worker)."""
        self.erasure = Erasure(
            envelope=self.envelope,
            indexer=self.indexer,
            blobs=self.blobs,
            sender=settings.email_sender(),
            mail=settings.mail(),
            catalog=catalog,
            clock=lambda: self.clock(),
        )
        self.clock: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.UTC)


def services(request: Request) -> Services:
    svc: Services = request.app.state.services
    return svc


def session(svc: Annotated[Services, Depends(services)]) -> Iterator[Session]:
    """One transaction per request: committed on success, rolled back on any error."""
    with Session(svc.engine) as db:
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise


Svc = Annotated[Services, Depends(services)]

# scope="function": commit (or roll back) *before* the response is sent. With the default
# ("request") the commit ran after responding, so a client reading right after a successful
# POST could see old data — and a failed commit would follow a success response.
Db = Annotated[Session, Depends(session, scope="function")]


def current_admin(request: Request, svc: Svc, db: Db) -> Admin:
    """The signed-in Rule Studio admin, or 401."""
    admin = svc.admin_auth.current(db, request.cookies.get(COOKIE))
    if admin is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "sign in required")
    return admin


def admin_write(request: Request, admin: Annotated[Admin, Depends(current_admin)]) -> Admin:
    """Admin actions that change something also need a custom header (defence against CSRF)."""
    if request.headers.get(ADMIN_WRITE_HEADER) != "1":
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"missing {ADMIN_WRITE_HEADER} header")
    return admin
