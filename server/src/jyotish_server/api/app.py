"""HTTP API (FastAPI). Thin: validation and services live in the domain modules.

Run locally with ``make api`` (http://127.0.0.1:8000/docs for the interactive documentation).
"""

import datetime as dt
import uuid
from collections import OrderedDict
from dataclasses import replace
from typing import Annotated, Any, Literal

import structlog
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import text

from jyotish_engine.chrono import load_zone
from jyotish_server import analytics, geoip
from jyotish_server.admin_auth import COOKIE, Admin, Invite, Person
from jyotish_server.analytics import Dashboard, EventName
from jyotish_server.api.deps import (
    Db,
    Services,
    Svc,
    admin_write,
    current_admin,
)
from jyotish_server.api.ratelimit import RateLimitedError, rate_limited
from jyotish_server.api.ratelimit import check as check_rate
from jyotish_server.db import Place, make_engine
from jyotish_server.file_names import content_disposition
from jyotish_server.fulfilment import order_filename, read_report
from jyotish_server.geo import PlaceResult, nearest_place, search_places
from jyotish_server.logging import configure_logging
from jyotish_server.orders import (
    CreatedOrder,
    OrderError,
    OrderRequest,
    OrderView,
    create_order,
    find_order,
    load_catalog,
    order_status,
)
from jyotish_server.orders.catalog import SkyPlace
from jyotish_server.orders.status import OrderStatus
from jyotish_server.payments import (
    CheckoutInfo,
    FakeGateway,
    GatewayError,
    SignatureError,
    WebhookResult,
    confirm_checkout,
    handle_webhook,
    release_free_order,
    start_payment,
)
from jyotish_server.preview import (
    ChartPreview,
    PreviewRequest,
    build_preview,
    preview_document,
)
from jyotish_server.reports import kundli_config
from jyotish_server.reports.render import render_preview_html
from jyotish_server.settings import Settings, get_settings
from jyotish_server.sky import SkyNow, sky_now
from jyotish_server.studio.changes import StudioError
from jyotish_server.studio.routes import blocks_router, releases_router
from jyotish_server.studio.routes import router as studio_router
from jyotish_server.support.routes import router as support_router
from jyotish_server.tools.festivals import Festivals, festivals
from jyotish_server.tools.hindu_calendar import MonthCalendar, month_calendar
from jyotish_server.tools.horoscope.common import DailyHoroscope
from jyotish_server.tools.horoscope.nakshatra import NakshatraDay, nakshatra_day
from jyotish_server.tools.horoscope.periodic import (
    PeriodHoroscope,
    PeriodKind,
    period_span,
    periodic_horoscope,
)
from jyotish_server.tools.horoscope.vedic import vedic_horoscope
from jyotish_server.tools.horoscope.western import western_horoscope
from jyotish_server.tools.insights import (
    ChartInsight,
    DashaInsight,
    InsightKind,
    ManglikInsight,
    SadeSatiInsight,
    TransitsInsight,
    VargasInsight,
    YogasInsight,
    build_insight,
)
from jyotish_server.tools.milan import MilanRequest, MilanScore, guna_milan
from jyotish_server.tools.muhurat import Muhurat, muhurat
from jyotish_server.tools.panchang import DailyPanchang, PanchangError, daily_panchang

log = structlog.get_logger()


class ProductOut(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    description: str
    amount: int
    currency: str
    available: bool
    """On sale."""
    orderable: bool
    """Can be ordered here: on sale, or built and unreleased in development."""
    highlights: list[str]
    coming_note: str | None
    beta_note: str | None = None
    """On the free site: what in this report is still being checked."""
    people: int
    """How many people's birth details the order form asks for (2 for Kundli Milan)."""
    list_amount: int | None
    """The usual price, shown struck through."""
    offer_amount: int
    """The offer price; on the free site the price it will have (``amount`` is then 0)."""
    group: str
    """main (the tiers, also on the home page) or focused (one part of life)."""
    pages: str | None


class CheckoutConfirmation(BaseModel):
    """What the gateway's checkout widget hands the browser after a successful payment."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    gateway_order_id: str
    payment_id: str
    signature: str


class Position(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class DeletionRequestIn(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    email: EmailStr


DELETION_ACCEPTED = (
    "If we hold any data for this address, we have emailed a link to confirm its deletion."
)


class AdminSignInLinkIn(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    email: EmailStr


class AdminSessionIn(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    link_id: uuid.UUID
    token: str = Field(min_length=20, max_length=128)
    trust: bool = False
    """Keep this device signed in for 90 days (instead of 12 hours)."""


class AdminInviteIn(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    email: EmailStr


class AdminMe(BaseModel):
    email: str
    owner: bool


ADMIN_LINK_SENT = "If this address may sign in, we have emailed a sign-in link."


def _error(code: str, message: str, http_status: int, **details: Any) -> JSONResponse:
    return JSONResponse(
        status_code=http_status,
        content={"error": {"code": code, "message": message, "details": details}},
    )


async def _validation_error(_request: Request, exc: Exception) -> JSONResponse:
    """Which fields are wrong and why, without echoing the submitted values (personal data)."""
    assert isinstance(exc, RequestValidationError)
    fields = [
        {"field": ".".join(str(p) for p in err["loc"][1:]), "message": err["msg"]}
        for err in exc.errors()
    ]
    return _error("invalid_request", "Some fields are missing or invalid.", 422, fields=fields)


async def _order_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, OrderError)
    http_status = 404 if exc.code == "order_not_found" else 422
    return _error(exc.code, str(exc), http_status, **exc.details)


async def _studio_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StudioError)
    return _error(exc.code, str(exc), exc.http_status)


async def _rate_limited(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RateLimitedError)
    response = _error(
        "rate_limited",
        f"Too many requests. Please wait {exc.retry_after} seconds and try again.",
        429,
        retry_after=exc.retry_after,
    )
    response.headers["Retry-After"] = str(exc.retry_after)
    return response


async def _panchang_error(_request: Request, exc: Exception) -> JSONResponse:
    return _error("not_calculable", str(exc).capitalize() + ".", 422)


_HOROSCOPES: OrderedDict[tuple[str, dt.date, str], DailyHoroscope] = OrderedDict()
"""Each day's horoscope per system and rule release, worked out once (recent days are kept)."""
_STARS: OrderedDict[dt.date, NakshatraDay] = OrderedDict()
"""Each day's nakshatra predictions, worked out once (recent days are kept)."""
_MONTHS: OrderedDict[tuple[int, int, int], MonthCalendar] = OrderedDict()
"""Each place's month of the Hindu calendar, worked out once (recent ones are kept)."""
_PERIODS: OrderedDict[tuple[str, dt.date, str], PeriodHoroscope] = OrderedDict()
"""Each week's, month's and year's horoscope per rule release, worked out once."""


async def _signature_error(_request: Request, _exc: Exception) -> JSONResponse:
    return _error("invalid_signature", "The payment response could not be verified.", 400)


async def _gateway_error(_request: Request, exc: Exception) -> JSONResponse:
    # The reason goes to the log (e.g. "HTTP 401: Authentication failed" means wrong keys);
    # the customer sees a plain retry message.
    log.warning("payment_gateway_error", reason=str(exc))
    return _error(
        "payment_gateway_unavailable", "The payment service is unavailable; please retry.", 502
    )


class BrowserEvent(BaseModel):
    """A page view sent by the browser (first-party analytics, ADR-0016)."""

    model_config = ConfigDict(extra="forbid")

    name: Literal["page_view"]
    path: str = Field(max_length=500)
    referrer: str | None = Field(default=None, max_length=500)
    region: str | None = Field(default=None, max_length=60)
    """The browser's time zone, e.g. Asia/Kolkata (no IP address is used)."""
    language: str | None = Field(default=None, max_length=20)


def visit_of(
    svc: Svc,
    request: Request,
    user_agent: Annotated[str | None, Header()] = None,
    x_rashiko_visitor: Annotated[str | None, Header(max_length=64)] = None,
    x_rashiko_session: Annotated[str | None, Header(max_length=64)] = None,
) -> analytics.Visit:
    """Who is asking, as far as analytics goes: the browser's random IDs, if it sent them, and
    the approximate city of the address the request came from (the address is not kept)."""
    visitor = analytics.parse_id(x_rashiko_visitor)
    return analytics.Visit(
        visitor=visitor,
        session=analytics.parse_id(x_rashiko_session),
        user_agent=user_agent,
        place=geoip.locate(request.client.host if request.client else None, svc.settings.geoip_path)
        if visitor is not None  # tracking refused: not even looked up
        else None,
    )


Visit = Annotated[analytics.Visit, Depends(visit_of)]


def create_app(settings: Settings | None = None, *, svc: Services | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, settings.log_format)
    app = FastAPI(title="Jyotish API", version="0.1.0", docs_url="/docs", redoc_url=None)
    app.state.services = svc or Services(
        settings, make_engine(settings.database_url.get_secret_value()), load_catalog()
    )
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(OrderError, _order_error)
    app.add_exception_handler(SignatureError, _signature_error)
    app.add_exception_handler(StudioError, _studio_error)
    app.add_exception_handler(RateLimitedError, _rate_limited)
    app.add_exception_handler(GatewayError, _gateway_error)
    app.add_exception_handler(PanchangError, _panchang_error)
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Content-Type", "X-Order-Token"],
        )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/health/ready")
    def ready(db: Db) -> dict[str, str]:
        db.execute(text("SELECT 1"))
        return {"status": "ready"}

    @app.get("/api/products")
    def products(svc: Svc) -> list[ProductOut]:
        """Every tier, including those not on sale yet (shown as coming)."""
        catalog, allow = svc.catalog, svc.settings.unreleased_products_orderable
        return [
            ProductOut(
                id=p.id,
                name=p.name,
                description=p.description,
                amount=p.amount,
                currency=catalog.currency,
                available=p.available,
                orderable=catalog.orderable(p.id, allow_unreleased=allow) is not None,
                highlights=list(p.highlights),
                coming_note=p.coming_note,
                beta_note=p.beta_note if svc.settings.free_orders else None,
                people=p.people,
                list_amount=p.list_amount,
                offer_amount=p.offer_amount or p.amount,
                group=p.group,
                pages=p.pages,
            )
            for p in catalog.products
        ]

    @app.post("/api/preview", dependencies=[Depends(rate_limited("preview"))])
    def preview(svc: Svc, db: Db, body: PreviewRequest, visit: Visit) -> ChartPreview:
        """The free preview: computed and returned, nothing stored."""
        chart = build_preview(
            db,
            body,
            ephemeris=svc.ephemeris,
            profile=svc.profile,
            rule_set=svc.rule_sets(db),
            now=svc.clock(),
        )
        analytics.record(db, EventName.CHART_PREVIEW, visit, now=svc.clock())
        return chart

    @app.post(
        "/api/preview/pdf",
        dependencies=[Depends(rate_limited("preview_pdf"))],
        response_class=Response,
        responses={200: {"content": {"application/pdf": {}}}},
    )
    def preview_pdf(svc: Svc, db: Db, body: PreviewRequest, visit: Visit) -> Response:
        """The free preview as a PDF, made on request and not stored."""
        now = svc.clock()
        chart = build_preview(
            db,
            body,
            ephemeris=svc.ephemeris,
            profile=svc.profile,
            rule_set=svc.rule_sets(db),
            now=now,
        )
        document = preview_document(chart, svc.profile, kundli_config(), now)
        pdf = svc.renderer.render(render_preview_html(document))
        analytics.record(db, EventName.PREVIEW_PDF, visit, now=now)
        return Response(
            pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition": content_disposition("Janma-Kundli.pdf"),
                "Cache-Control": "no-store",
            },
        )

    @app.get("/api/sky")
    def sky(
        svc: Svc,
        db: Db,
        request: Request,
        geonames_id: Annotated[int | None, Query(gt=0)] = None,
    ) -> SkyNow:
        """The chart of this moment over a place: the catalogue's sky place (Ujjain) unless
        ``geonames_id`` names another (the visitor's own town, from the home page)."""
        place = svc.catalog.sky_place
        if geonames_id is not None:
            check_rate(svc, "panchang", request.client.host if request.client else "unknown")
            row = db.get(Place, geonames_id)
            if row is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown place")
            place = SkyPlace(
                label=row.label.split(",")[0],
                latitude=row.latitude,
                longitude=row.longitude,
                timezone=row.timezone,
            )
        return sky_now(place, svc.clock(), svc.ephemeris, svc.profile)

    @app.get("/api/panchang", dependencies=[Depends(rate_limited("panchang"))])
    def panchang(
        svc: Svc,
        db: Db,
        visit: Visit,
        geonames_id: Annotated[int, Query(gt=0)],
        date: dt.date | None = None,
    ) -> DailyPanchang:
        """The day's panchang for a place: the five limbs with their end times, sunrise and
        sunset, Rahu Kaal, Yamaganda, Gulika and Abhijit. ``date`` defaults to today there."""
        place = db.get(Place, geonames_id)
        if place is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown place")
        day = date or svc.clock().astimezone(load_zone(place.timezone)).date()
        if not dt.date(1900, 1, 1) <= day <= dt.date(2100, 12, 31):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "date out of range")
        analytics.record(db, EventName.PANCHANG, visit, now=svc.clock(), detail=place.label)
        return daily_panchang(
            place=place.label,
            latitude=place.latitude,
            longitude=place.longitude,
            timezone=place.timezone,
            day=day,
            ephemeris=svc.ephemeris,
            profile=svc.profile,
        )

    @app.get("/api/panchang/month", dependencies=[Depends(rate_limited("panchang"))])
    def panchang_month(
        svc: Svc,
        db: Db,
        geonames_id: Annotated[int, Query(gt=0)],
        year: Annotated[int | None, Query(ge=1901, le=2099)] = None,
        month: Annotated[int | None, Query(ge=1, le=12)] = None,
    ) -> MonthCalendar:
        """A month of the Hindu calendar for a place: each day's tithi, nakshatra and yoga at
        sunrise, sunrise and sunset, the lunar month (purnimanta and amanta), the Samvat year,
        Ekadashi, Purnima, Amavasya, Sankranti and festivals. Defaults to this month there."""
        place = db.get(Place, geonames_id)
        if place is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown place")
        today = svc.clock().astimezone(load_zone(place.timezone)).date()
        key = (geonames_id, year or today.year, month or today.month)
        if key not in _MONTHS:
            _MONTHS[key] = month_calendar(
                year=key[1],
                month=key[2],
                place=place.label,
                latitude=place.latitude,
                longitude=place.longitude,
                timezone=place.timezone,
                ephemeris=svc.ephemeris,
                profile=svc.profile,
            )
            while len(_MONTHS) > 64:
                _MONTHS.popitem(last=False)
        return _MONTHS[key]

    @app.get("/api/festivals", dependencies=[Depends(rate_limited("panchang"))])
    def festival_dates(
        svc: Svc,
        db: Db,
        geonames_id: Annotated[int, Query(gt=0)],
        year: Annotated[int | None, Query(ge=1901, le=2099)] = None,
    ) -> Festivals:
        """The year's main Hindu festivals for a place, computed from the Sun and the Moon.
        ``year`` defaults to this year there."""
        place = db.get(Place, geonames_id)
        if place is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown place")
        return festivals(
            year=year or svc.clock().astimezone(load_zone(place.timezone)).year,
            place=place.label,
            latitude=place.latitude,
            longitude=place.longitude,
            timezone=place.timezone,
            ephemeris=svc.ephemeris,
            profile=svc.profile,
        )

    @app.get("/api/muhurat", dependencies=[Depends(rate_limited("panchang"))])
    def muhurat_day(
        svc: Svc,
        db: Db,
        geonames_id: Annotated[int, Query(gt=0)],
        date: dt.date | None = None,
    ) -> Muhurat:
        """The day's Choghadiya, horas, Brahma muhurta, Abhijit and the periods to avoid for a
        place. ``date`` defaults to today there."""
        place = db.get(Place, geonames_id)
        if place is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown place")
        day = date or svc.clock().astimezone(load_zone(place.timezone)).date()
        if not dt.date(1900, 1, 1) <= day <= dt.date(2100, 12, 31):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "date out of range")
        return muhurat(
            place=place.label,
            latitude=place.latitude,
            longitude=place.longitude,
            timezone=place.timezone,
            day=day,
            ephemeris=svc.ephemeris,
            profile=svc.profile,
        )

    @app.get("/api/horoscope/nakshatra")
    def nakshatra_horoscope(svc: Svc, date: dt.date | None = None) -> NakshatraDay:
        """The day's Tara Bala for each of the 27 birth nakshatras, with the next six days
        (docs/specs/nakshatra-predictions.md). ``date`` defaults to today in India; from
        yesterday to a week ahead. Registered before ``/api/horoscope/{system}``, which would
        otherwise take "nakshatra" for a system."""
        sky = svc.catalog.sky_place
        today = svc.clock().astimezone(load_zone(sky.timezone)).date()
        day = date or today
        if not today - dt.timedelta(days=1) <= day <= today + dt.timedelta(days=7):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "date out of range")
        if day not in _STARS:
            _STARS[day] = nakshatra_day(
                day, place=sky, ephemeris=svc.ephemeris, profile=svc.profile
            )
            while len(_STARS) > 16:
                _STARS.popitem(last=False)
        return _STARS[day]

    @app.get("/api/horoscope/{system}")
    def horoscope(
        svc: Svc, db: Db, system: Literal["vedic", "western"], date: dt.date | None = None
    ) -> DailyHoroscope:
        """The daily horoscope for all twelve signs: ``vedic`` (Moon sign, sidereal, Chandra
        gochara) or ``western`` (Sun sign, tropical, solar houses and aspects); two separate
        methods (docs/specs/daily-horoscope.md). ``date`` defaults to today in India; from
        yesterday to a week ahead."""
        sky = svc.catalog.sky_place
        today = svc.clock().astimezone(load_zone(sky.timezone)).date()
        day = date or today
        if not today - dt.timedelta(days=1) <= day <= today + dt.timedelta(days=7):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "date out of range")
        rules = svc.rule_sets(db)
        key = (system, day, rules.version)
        if key not in _HOROSCOPES:
            _HOROSCOPES[key] = (
                vedic_horoscope(
                    day, place=sky, ephemeris=svc.ephemeris, profile=svc.profile, texts=rules.texts
                )
                if system == "vedic"
                else western_horoscope(
                    day,
                    place=sky,
                    ephemeris=svc.ephemeris,
                    tropical=svc.ephemeris,
                    profile=svc.profile,
                )
            )
            while len(_HOROSCOPES) > 32:
                _HOROSCOPES.popitem(last=False)
        return _HOROSCOPES[key]

    @app.get("/api/horoscope/vedic/{kind}")
    def period_horoscope(
        svc: Svc, db: Db, kind: PeriodKind, offset: Annotated[int, Query(ge=0, le=1)] = 0
    ) -> PeriodHoroscope:
        """The weekly (Monday to Sunday), monthly or yearly Vedic horoscope for all twelve Moon
        signs (docs/specs/periodic-horoscope.md): the current period, or the next with
        ``offset=1``. From 1 December the year is the coming one."""
        sky = svc.catalog.sky_place
        today = svc.clock().astimezone(load_zone(sky.timezone)).date()
        start, end = period_span(kind, today, offset)
        rules = svc.rule_sets(db)
        key = (kind, start, rules.version)
        if key not in _PERIODS:
            _PERIODS[key] = periodic_horoscope(
                kind,
                start,
                end,
                place=sky,
                ephemeris=svc.ephemeris,
                profile=svc.profile,
                texts=rules.texts,
            )
            while len(_PERIODS) > 12:
                _PERIODS.popitem(last=False)
        return _PERIODS[key]

    @app.post("/api/insights/{kind}", dependencies=[Depends(rate_limited("insights"))])
    def insight(
        svc: Svc, db: Db, kind: InsightKind, body: PreviewRequest, visit: Visit
    ) -> (
        DashaInsight
        | YogasInsight
        | TransitsInsight
        | VargasInsight
        | ManglikInsight
        | ChartInsight
        | SadeSatiInsight
    ):
        """One part of a chart from the birth details (Insights: the dasha periods, yogas and
        doshas, transits now, or the divisional charts); computed on request, nothing stored."""
        result = build_insight(
            db,
            kind,
            body,
            ephemeris=svc.ephemeris,
            profile=svc.profile,
            rules=svc.rule_sets(db),
            sky_place=svc.catalog.sky_place,
            now=svc.clock(),
        )
        analytics.record(db, EventName.INSIGHT, visit, now=svc.clock(), detail=kind)
        return result

    @app.post("/api/tools/milan", dependencies=[Depends(rate_limited("milan"))])
    def milan(svc: Svc, db: Db, body: MilanRequest, visit: Visit) -> MilanScore:
        """The free guna milan of two birth charts: computed on request, nothing stored."""
        score = guna_milan(db, body, ephemeris=svc.ephemeris, profile=svc.profile, now=svc.clock())
        analytics.record(db, EventName.MILAN, visit, now=svc.clock())
        return score

    @app.get("/api/places", dependencies=[Depends(rate_limited("places"))])
    def places(
        svc: Svc,
        db: Db,
        q: Annotated[str, Query(min_length=2, max_length=100)],
        country: Annotated[str | None, Query(pattern=r"^[A-Za-z]{2}$")] = None,
        limit: Annotated[int, Query(ge=1, le=25)] = 10,
    ) -> list[PlaceResult]:
        return search_places(
            db.connection(),
            q,
            country=country,
            prefer_country=svc.catalog.prefer_country,
            limit=limit,
        )

    @app.post("/api/places/nearest", dependencies=[Depends(rate_limited("places"))])
    def nearest(db: Db, body: Position) -> PlaceResult:
        """The town nearest a position (from the visitor's browser, if they allow it). The
        position comes in the body, so it never appears in an address or a log line; it is used
        for this answer only and not stored."""
        place = nearest_place(db.connection(), body.latitude, body.longitude)
        if place is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "no town near this position")
        return place

    @app.post(
        "/api/orders",
        status_code=status.HTTP_201_CREATED,
        dependencies=[Depends(rate_limited("order"))],
    )
    def place_order(svc: Svc, db: Db, body: OrderRequest, visit: Visit) -> CreatedOrder:
        created = create_order(
            db,
            body,
            catalog=svc.catalog,
            envelope=svc.envelope,
            indexer=svc.indexer,
            profile_id=svc.settings.calculation_profile,
            now=svc.clock(),
            allow_unreleased=svc.settings.unreleased_products_orderable,
        )
        if created.amount == 0:  # the free site: no payment, the report is made right away
            release_free_order(db, created.order_id, svc.clock())
            created = created.model_copy(update={"status": OrderStatus.PAID})
        product = svc.catalog.get(body.product_id)
        analytics.record(
            db, EventName.ORDER, visit, now=svc.clock(), detail=product.name if product else None
        )
        return created

    @app.get("/api/orders/{order_id}")
    def get_order(
        svc: Svc, db: Db, order_id: uuid.UUID, x_order_token: Annotated[str, Header(max_length=128)]
    ) -> OrderView:
        view = order_status(db, order_id, x_order_token, svc.catalog)
        if view is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
        return view

    @app.get(
        "/api/orders/{order_id}/report",
        response_class=Response,
        responses={200: {"content": {"application/pdf": {}}}},
    )
    def download_report(
        svc: Svc,
        db: Db,
        order_id: uuid.UUID,
        x_order_token: Annotated[str, Header(max_length=128)],
        visit: Visit,
    ) -> Response:
        """The report PDF, for whoever holds the order's status link (same secret as the page)."""
        order = find_order(db, order_id, x_order_token)
        if order is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
        try:
            pdf = read_report(db, svc.envelope, svc.blobs, order.id)
        except LookupError:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "report not ready") from None
        product = svc.catalog.get(order.product_id)
        filename = order_filename(db, svc.envelope, order, svc.catalog)
        analytics.record(
            db,
            EventName.REPORT_DOWNLOAD,
            visit,
            now=svc.clock(),
            detail=product.name if product else None,
        )
        return Response(
            pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition": content_disposition(filename),
                "Cache-Control": "no-store",
            },
        )

    @app.delete("/api/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_order(
        svc: Svc, db: Db, order_id: uuid.UUID, x_order_token: Annotated[str, Header(max_length=128)]
    ) -> None:
        """Delete the order's birth details and report now, for whoever holds its status link
        (on the free site there is no email address to ask for deletion with)."""
        order = find_order(db, order_id, x_order_token)
        if order is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
        if OrderStatus(order.status) in (OrderStatus.PAID, OrderStatus.GENERATING):
            raise HTTPException(status.HTTP_409_CONFLICT, "the report is still being made")
        svc.erasure.erase_orders(db, [order.id], reason="customer_deleted")

    @app.post("/api/orders/{order_id}/payment", dependencies=[Depends(rate_limited("payment"))])
    def begin_payment(
        svc: Svc, db: Db, order_id: uuid.UUID, x_order_token: Annotated[str, Header(max_length=128)]
    ) -> CheckoutInfo:
        return start_payment(db, svc.gateway, order_id, x_order_token, svc.clock())

    @app.post("/api/orders/{order_id}/payment/confirm")
    def confirm_payment(
        svc: Svc,
        db: Db,
        order_id: uuid.UUID,
        body: CheckoutConfirmation,
        x_order_token: Annotated[str, Header(max_length=128)],
    ) -> dict[str, str]:
        new_status = confirm_checkout(
            db,
            svc.gateway,
            order_id,
            x_order_token,
            gateway_order_id=body.gateway_order_id,
            payment_id=body.payment_id,
            signature=body.signature,
            now=svc.clock(),
        )
        return {"status": new_status.value}

    if isinstance(app.state.services.gateway, FakeGateway) and settings.app_env != "prod":

        @app.post("/api/dev/fake-checkout/{order_id}", include_in_schema=False)
        def fake_checkout(
            svc: Svc,
            db: Db,
            order_id: uuid.UUID,
            x_order_token: Annotated[str, Header(max_length=128)],
        ) -> dict[str, str]:
            """Development only (fake gateway): pay as Razorpay Checkout would, signed."""
            gateway = svc.gateway
            assert isinstance(gateway, FakeGateway)
            info = start_payment(db, gateway, order_id, x_order_token, svc.clock())
            response = gateway.checkout_response(info.gateway_order_id)
            new_status = confirm_checkout(
                db,
                gateway,
                order_id,
                x_order_token,
                gateway_order_id=info.gateway_order_id,
                now=svc.clock(),
                **response,
            )
            return {"status": new_status.value}

    @app.post("/api/webhooks/{gateway_name}")
    async def webhook(
        request: Request,
        svc: Svc,
        db: Db,
        gateway_name: str,
        x_razorpay_signature: Annotated[str, Header(max_length=256)],
        x_razorpay_event_id: Annotated[str, Header(max_length=128)],
    ) -> WebhookResult:
        if gateway_name != svc.gateway.name:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown gateway")
        body = await request.body()  # the exact bytes: the signature covers them
        event = svc.gateway.parse_webhook(body, x_razorpay_signature, x_razorpay_event_id)
        return handle_webhook(db, svc.gateway, event, svc.clock())

    @app.post(
        "/api/deletion-requests",
        status_code=status.HTTP_202_ACCEPTED,
        dependencies=[Depends(rate_limited("deletion"))],
    )
    def request_deletion(svc: Svc, db: Db, body: DeletionRequestIn) -> dict[str, str]:
        svc.erasure.request_deletion(db, body.email)
        return {"message": DELETION_ACCEPTED}  # identical whether or not data exists

    @app.post("/api/deletion-requests/{request_id}/confirm")
    def confirm_deletion(
        svc: Svc,
        db: Db,
        request_id: uuid.UUID,
        x_deletion_token: Annotated[str, Header(max_length=128)],
    ) -> dict[str, int]:
        count = svc.erasure.confirm_deletion(db, request_id, x_deletion_token)
        if count is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "link invalid or expired")
        return {"deleted_orders": count}

    @app.post(
        "/api/admin/sign-in-link",
        status_code=status.HTTP_202_ACCEPTED,
        dependencies=[Depends(rate_limited("admin_link"))],
    )
    def admin_sign_in_link(svc: Svc, db: Db, body: AdminSignInLinkIn) -> dict[str, str]:
        svc.admin_auth.request_link(db, body.email)
        return {"message": ADMIN_LINK_SENT}  # identical for admins and everyone else

    @app.post(
        "/api/events",
        status_code=status.HTTP_204_NO_CONTENT,
        dependencies=[Depends(rate_limited("events"))],
    )
    def browser_event(svc: Svc, db: Db, body: BrowserEvent, visit: Visit) -> None:
        """A page view, for the admin dashboard (ADR-0016). Always 204: nothing to tell."""
        analytics.record(
            db,
            EventName(body.name),
            replace(visit, region=body.region, language=body.language),
            now=svc.clock(),
            path=body.path,
            referrer=body.referrer,
        )

    @app.get("/api/admin/analytics", dependencies=[Depends(current_admin)])
    def admin_analytics(
        svc: Svc,
        db: Db,
        days: Annotated[int, Query(ge=1, le=400)] = 30,
        end: dt.date | None = None,
        device: Annotated[str | None, Query(max_length=40)] = None,
        browser: Annotated[str | None, Query(max_length=40)] = None,
        os: Annotated[str | None, Query(max_length=40)] = None,
        region: Annotated[str | None, Query(max_length=60)] = None,
        country: Annotated[str | None, Query(max_length=60)] = None,
        city: Annotated[str | None, Query(max_length=140)] = None,
        source: Annotated[str | None, Query(max_length=120)] = None,
        page: Annotated[str | None, Query(max_length=200)] = None,
    ) -> Dashboard:
        """The dashboard: the ``days`` days up to ``end`` (default today), India time, for the
        visits matching every filter given, with the period before for comparison."""
        zone = load_zone("Asia/Kolkata")
        last = end or svc.clock().astimezone(zone).date()
        filters = analytics.Filters(
            device=device,
            browser=browser,
            os=os,
            region=region,
            country=country,
            city=city,
            source=source,
            page=page,
        )
        return analytics.dashboard(db, last - dt.timedelta(days=days - 1), last, zone, filters)

    @app.post("/api/admin/session")
    def admin_session(svc: Svc, db: Db, body: AdminSessionIn, request: Request) -> JSONResponse:
        agent = analytics.parse_agent(request.headers.get("user-agent"))
        signed = svc.admin_auth.sign_in(
            db,
            body.link_id,
            body.token,
            trusted=body.trust,
            device=None if agent.bot else f"{agent.browser} on {agent.os}",
        )
        if signed is None:
            return _error("invalid_link", "This sign-in link is invalid, used or expired.", 401)
        response = JSONResponse({"signed_in": True})
        response.set_cookie(
            COOKIE,
            signed.token,
            max_age=int((signed.expires_at - svc.clock()).total_seconds()),
            path="/api",
            httponly=True,
            secure=svc.settings.secure_cookies,
            samesite="strict",
        )
        return response

    @app.get("/api/admin/me")
    def admin_me(admin: Annotated[Admin, Depends(current_admin)]) -> AdminMe:
        return AdminMe(email=admin.email, owner=admin.owner)

    @app.get("/api/admin/people")
    def admin_people(
        svc: Svc, db: Db, admin: Annotated[Admin, Depends(current_admin)]
    ) -> list[Person]:
        """Everyone with access and their signed-in devices (an admin who is not an owner sees
        only themselves)."""
        return list(svc.admin_auth.people(db, admin))

    @app.post("/api/admin/people", status_code=status.HTTP_201_CREATED)
    def admin_invite(
        svc: Svc, db: Db, body: AdminInviteIn, admin: Annotated[Admin, Depends(admin_write)]
    ) -> Invite:
        """Give someone access: returns a sign-in link, valid a week, for the owner to send."""
        if not admin.owner:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "only an owner can add people")
        return svc.admin_auth.invite(db, admin, str(body.email))

    @app.delete("/api/admin/people/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
    def admin_remove(
        svc: Svc, db: Db, member_id: uuid.UUID, admin: Annotated[Admin, Depends(admin_write)]
    ) -> None:
        if not admin.owner:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "only an owner can remove people")
        if not svc.admin_auth.remove(db, admin, member_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "no such person")

    @app.delete("/api/admin/devices/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
    def admin_sign_out_device(
        svc: Svc, db: Db, session_id: uuid.UUID, admin: Annotated[Admin, Depends(admin_write)]
    ) -> None:
        if not svc.admin_auth.sign_out_device(db, admin, session_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "no such device")

    @app.post("/api/admin/sign-out")
    def admin_sign_out(
        request: Request, svc: Svc, db: Db, _admin: Annotated[Admin, Depends(admin_write)]
    ) -> JSONResponse:
        svc.admin_auth.sign_out(db, request.cookies.get(COOKIE))
        response = JSONResponse({"signed_out": True})
        response.delete_cookie(
            COOKIE,
            path="/api",
            httponly=True,
            secure=svc.settings.secure_cookies,
            samesite="strict",
        )
        return response

    app.include_router(studio_router)
    app.include_router(blocks_router)
    app.include_router(releases_router)
    app.include_router(support_router)
    return app
