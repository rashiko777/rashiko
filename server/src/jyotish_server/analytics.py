"""First-party analytics (ADR-0016): who visits, what they use, what they download.

Our own, in our own database, read only in the admin dashboard; nothing goes to another company.

- Page views come from the browser (``POST /api/events``); actions (a chart, a milan, a
  panchang, an order, a report download) are recorded by the API when they succeed, so they are
  counted even when the browser's call to ``/api/events`` is blocked.
- A visitor is a random ID the browser keeps (localStorage), sent in ``X-Rashiko-Visitor``; a
  visit (session) is another random ID that ends after 30 minutes without activity. Neither is a
  cookie, neither is linked to an order, a name, a birth detail or an IP address. Browsers that
  ask not to be tracked (Do Not Track, Global Privacy Control) send nothing.
- Paths are stored without query or fragment, with IDs replaced by ``:id``, so an order's
  private link can never be recorded.
- Events are kept 14 months (as Google Analytics' longest setting), then deleted.
- The approximate city and country come from the IP address, looked up in a database on our own
  server (``geoip``); the address itself is never stored. Without that database, the country is
  read from the browser's time zone (``Asia/Kolkata`` is India).
"""

import datetime as dt
import re
import uuid
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from pathlib import Path
from typing import Any, Final
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from jyotish_server.db import AnalyticsEvent, Order
from jyotish_server.geoip import GeoPlace

RETENTION: Final = dt.timedelta(days=425)  # 14 months
SITE_HOSTS: Final = frozenset({"rashiko.com", "www.rashiko.com", "localhost", "127.0.0.1"})


class EventName(StrEnum):
    PAGE_VIEW = "page_view"
    CHART_PREVIEW = "chart_preview"
    PREVIEW_PDF = "preview_pdf"
    MILAN = "milan"
    INSIGHT = "insight"
    PANCHANG = "panchang"
    ORDER = "order"
    REPORT_DOWNLOAD = "report_download"


BROWSER_EVENTS: Final = frozenset({EventName.PAGE_VIEW})
"""The only events the browser may send; the rest are recorded by the API itself."""

FEATURES: Final[dict[EventName, str]] = {
    EventName.CHART_PREVIEW: "Free chart (on screen)",
    EventName.PREVIEW_PDF: "Free chart (PDF download)",
    EventName.MILAN: "Kundali milan",
    EventName.INSIGHT: "Insights (dasha, yogas, transits, charts)",
    EventName.PANCHANG: "Panchang for a city",
    EventName.ORDER: "Report ordered",
    EventName.REPORT_DOWNLOAD: "Report downloaded",
}

_ID_SEGMENT = re.compile(r"^(?:[0-9a-fA-F-]{32,36}|\d{3,})$")
_BOT = re.compile(
    r"bot|crawl|spider|slurp|preview|monitor|curl|wget|python|httpx|go-http|headless|lighthouse",
    re.IGNORECASE,
)


def clean_path(path: str) -> str:
    """``/order/status?o=…#token`` -> ``/order/status``; IDs become ``:id``."""
    bare = urlsplit(path).path or "/"
    parts = [":id" if _ID_SEGMENT.match(p) else p for p in bare.split("/")]
    return "/".join(parts)[:200]


def referrer_host(referrer: str | None) -> str | None:
    """The other site's host name (``www.google.com``); None for our own pages or none."""
    if not referrer:
        return None
    host = (urlsplit(referrer).hostname or "").lower()
    if not host or host in SITE_HOSTS or host.endswith(".rashiko.com"):
        return None
    return host[:100]


@dataclass(frozen=True)
class Agent:
    device: str
    browser: str
    os: str
    bot: bool


def parse_agent(user_agent: str | None) -> Agent:
    """Coarse device facts from the User-Agent; the header itself is not kept."""
    ua = user_agent or ""
    bot = not ua or bool(_BOT.search(ua))
    if re.search(r"iPad|Tablet|PlayBook|Silk|(Android(?!.*Mobile))", ua):
        device = "Tablet"
    elif re.search(r"Mobi|iPhone|iPod|Android", ua):
        device = "Mobile"
    else:
        device = "Desktop"
    browser = next(
        (
            name
            for pattern, name in (
                (r"Edg/", "Edge"),
                (r"OPR/|Opera", "Opera"),
                (r"SamsungBrowser", "Samsung Internet"),
                (r"Firefox/|FxiOS", "Firefox"),
                (r"Chrome/|CriOS", "Chrome"),
                (r"Safari/", "Safari"),
            )
            if re.search(pattern, ua)
        ),
        "Other",
    )
    os = next(
        (
            name
            for pattern, name in (
                (r"iPhone|iPad|iPod", "iOS"),
                (r"Android", "Android"),
                (r"Windows", "Windows"),
                (r"Mac OS X|Macintosh", "macOS"),
                (r"Linux", "Linux"),
            )
            if re.search(pattern, ua)
        ),
        "Other",
    )
    return Agent(device=device, browser=browser, os=os, bot=bot)


def parse_id(value: str | None) -> uuid.UUID | None:
    try:
        return uuid.UUID(value) if value else None
    except ValueError:
        return None


@dataclass(frozen=True)
class Visit:
    """What a request says about who is asking (all optional)."""

    visitor: uuid.UUID | None
    session: uuid.UUID | None
    user_agent: str | None
    region: str | None = None
    language: str | None = None
    place: GeoPlace | None = None
    """The approximate city and country, from the IP address (not kept)."""


def record(
    db: Session,
    name: EventName,
    visit: Visit,
    *,
    now: dt.datetime,
    path: str | None = None,
    referrer: str | None = None,
    detail: str | None = None,
) -> None:
    """Add one event; bots and visits without a visitor ID (tracking refused) are not counted."""
    agent = parse_agent(visit.user_agent)
    if agent.bot or visit.visitor is None:
        return
    db.add(
        AnalyticsEvent(
            occurred_at=now,
            name=name.value,
            visitor_id=visit.visitor,
            session_id=visit.session,
            path=clean_path(path) if path else None,
            referrer=referrer_host(referrer),
            device=agent.device,
            browser=agent.browser,
            os=agent.os,
            region=(visit.region or None) and visit.region[:40],
            language=(visit.language or None) and visit.language[:10],
            detail=detail[:60] if detail else None,
            city=visit.place.city if visit.place else None,
            country_code=visit.place.country_code if visit.place else None,
            latitude=visit.place.latitude if visit.place else None,
            longitude=visit.place.longitude if visit.place else None,
        )
    )


def purge(db: Session, now: dt.datetime) -> None:
    db.execute(delete(AnalyticsEvent).where(AnalyticsEvent.occurred_at < now - RETENTION))


# ----------------------------------------------------------------------------- the dashboard

_FROZEN = ConfigDict(frozen=True)


class Count(BaseModel):
    model_config = _FROZEN

    label: str
    value: int


class Day(BaseModel):
    model_config = _FROZEN

    date: dt.date
    visitors: int
    page_views: int
    downloads: int
    sessions: int = 0
    conversions: int = 0
    """Visits that ordered a report or downloaded a PDF."""


# Old names browsers still report, which zone.tab (current names only) does not list.
_ALIASES: Final = {
    "Asia/Calcutta": "IN", "Asia/Katmandu": "NP", "Asia/Saigon": "VN", "Asia/Rangoon": "MM",
    "Asia/Dacca": "BD", "Asia/Thimbu": "BT", "Europe/Kiev": "UA", "America/Buenos_Aires": "AR",
    "Australia/ACT": "AU", "Australia/NSW": "AU", "Canada/Eastern": "CA", "US/Eastern": "US",
    "US/Central": "US", "US/Mountain": "US", "US/Pacific": "US", "GB": "GB", "Asia/Istanbul": "TR",
}  # fmt: skip


# The usual English names where the IANA table's differ.
_NAMES: Final = {
    "GB": "United Kingdom", "KR": "South Korea", "KP": "North Korea", "CD": "DR Congo",
    "CG": "Congo", "MM": "Myanmar", "SZ": "Eswatini", "WS": "Samoa", "AS": "American Samoa",
}  # fmt: skip


@cache
def _zone_countries() -> tuple[dict[str, str], dict[str, str]]:
    """Time zone -> ISO country code, and code -> country name, from the IANA tables that ship
    with the ``tzdata`` package."""
    import tzdata

    folder = Path(tzdata.__file__).parent / "zoneinfo"

    def rows(name: str) -> list[list[str]]:
        text = (folder / name).read_text(encoding="utf-8")
        return [line.split("\t") for line in text.splitlines() if line and line[0] != "#"]

    zones = {r[2]: r[0] for r in rows("zone.tab")} | _ALIASES
    names = {r[0]: r[1] for r in rows("iso3166.tab")} | _NAMES
    return zones, names


def country_of(zone: str | None) -> tuple[str, str] | None:
    """The country (ISO code and name) of a browser time zone, if it belongs to one."""
    zones, names = _zone_countries()
    code = zones.get(zone or "")
    return (code, names.get(code, code)) if code else None


def place_country(attrs: Any) -> tuple[str, str] | None:
    """A visit's country: from its IP address when known, else from the browser's time zone."""
    code = getattr(attrs, "country_code", None)
    if code:
        return code, _zone_countries()[1].get(code, code)
    return country_of(attrs.region)


def place_city(attrs: Any) -> str | None:
    """A visit's city, as "Pune, India" (from the IP address; None if not known)."""
    city = getattr(attrs, "city", None)
    if not city:
        return None
    country = place_country(attrs)
    return f"{city}, {country[1]}" if country else city


def country_name(attrs: Any) -> str:
    found = place_country(attrs)
    return found[1] if found else "Unknown"


class Filters(BaseModel):
    """Narrow the dashboard to visits matching every given value (empty: all visits)."""

    model_config = _FROZEN

    device: str | None = None
    browser: str | None = None
    os: str | None = None
    region: str | None = None
    country: str | None = None
    """A country's name, as the dashboard shows it."""
    city: str | None = None
    """A city, as the dashboard shows it ("Pune, India")."""
    source: str | None = None
    """Where the visit came from: a referring site, or "Direct or unknown"."""
    page: str | None = None
    """Visits that saw a page whose path starts with this."""

    def active(self) -> bool:
        return any(v is not None for v in self.model_dump().values())


class Totals(BaseModel):
    """The headline numbers, for comparing a period with the one before it."""

    model_config = _FROZEN

    visitors: int
    new_visitors: int
    sessions: int
    """Visits (a visit without a visit ID, from a browser call the API counted, is one too)."""
    page_views: int
    downloads: int
    conversions: int
    bounce_rate: float
    """Share of visits that saw one page and did nothing else (0..1)."""
    average_duration: float
    """Seconds from a visit's first event to its last, averaged over visits."""


class OrdersSummary(BaseModel):
    model_config = _FROZEN

    orders: int
    paid: int
    revenue: int
    """Paid, in paise (INR)."""
    refunded: int
    by_product: tuple[Count, ...]
    revenue_by_product: tuple[Count, ...]
    """Paise, per product."""


class Options(BaseModel):
    """The values each filter can take in the period (most common first)."""

    model_config = _FROZEN

    devices: tuple[str, ...]
    browsers: tuple[str, ...]
    systems: tuple[str, ...]
    regions: tuple[str, ...]
    countries: tuple[str, ...] = ()
    cities: tuple[str, ...] = ()
    sources: tuple[str, ...]
    pages: tuple[str, ...]


class Country(BaseModel):
    model_config = _FROZEN

    code: str
    """ISO 3166 alpha-2, e.g. "IN"."""
    name: str
    visitors: int
    visits: int


class City(BaseModel):
    model_config = _FROZEN

    name: str
    """ "Pune, India"."""
    latitude: float
    longitude: float
    visitors: int
    visits: int


class Dashboard(BaseModel):
    model_config = _FROZEN

    start: dt.date
    end: dt.date
    visitors: int
    """Different browsers seen in the period (one person on two devices counts twice)."""
    new_visitors: int
    """Of those, seen for the first time in the period."""
    sessions: int
    page_views: int
    pages_per_session: float
    downloads: int
    """Reports downloaded (paid and free) plus free chart PDFs."""
    downloaders: int
    """Different visitors who downloaded something."""
    days: tuple[Day, ...]
    features: tuple[Count, ...]
    downloads_by_report: tuple[Count, ...]
    top_pages: tuple[Count, ...]
    referrers: tuple[Count, ...]
    devices: tuple[Count, ...]
    browsers: tuple[Count, ...]
    systems: tuple[Count, ...]
    regions: tuple[Count, ...]
    totals: Totals | None = None
    previous: Totals | None = None
    """The same numbers for the period of the same length just before."""
    funnel: tuple[Count, ...] = ()
    """Visits at each step from arriving to downloading a report."""
    hours: tuple[int, ...] = ()
    """Page views by hour of the day (0..23, local time)."""
    weekdays: tuple[int, ...] = ()
    """Page views by weekday (Monday first)."""
    entry_pages: tuple[Count, ...] = ()
    """The first page of each visit."""
    languages: tuple[Count, ...] = ()
    countries: tuple[Country, ...] = ()
    """Every country seen (from the IP address, else the browser's time zone), most visitors
    first; visits with neither are left out."""
    cities: tuple[City, ...] = ()
    """Every city seen (from the IP address), most visitors first."""
    orders: OrdersSummary | None = None
    options: Options | None = None
    filtered: bool = False


_DOWNLOADS: Final = (EventName.REPORT_DOWNLOAD.value, EventName.PREVIEW_PDF.value)
_CONVERSIONS: Final = (EventName.ORDER.value, *_DOWNLOADS)
_TOOLS: Final = (
    EventName.CHART_PREVIEW.value,
    EventName.MILAN.value,
    EventName.PANCHANG.value,
    EventName.INSIGHT.value,
)
DIRECT: Final = "Direct or unknown"


def _top(
    values: Iterable[str | None], limit: int = 10, blank: str = "Unknown"
) -> tuple[Count, ...]:
    counts = Counter(v or blank for v in values)
    return tuple(Count(label=k, value=v) for k, v in counts.most_common(limit))


def _load(db: Session, since: dt.datetime, until: dt.datetime) -> list[Any]:
    return list(
        db.execute(
            select(
                AnalyticsEvent.occurred_at,
                AnalyticsEvent.name,
                AnalyticsEvent.visitor_id,
                AnalyticsEvent.session_id,
                AnalyticsEvent.path,
                AnalyticsEvent.referrer,
                AnalyticsEvent.device,
                AnalyticsEvent.browser,
                AnalyticsEvent.os,
                AnalyticsEvent.region,
                AnalyticsEvent.language,
                AnalyticsEvent.city,
                AnalyticsEvent.country_code,
                AnalyticsEvent.latitude,
                AnalyticsEvent.longitude,
                AnalyticsEvent.detail,
            )
            .where(AnalyticsEvent.occurred_at >= since, AnalyticsEvent.occurred_at < until)
            .order_by(AnalyticsEvent.occurred_at)
        ).all()
    )


@dataclass
class _Visit:
    """A session (or, for events without one, the visitor), with what it looked like."""

    events: list[Any]

    @property
    def first(self) -> Any:
        return self.events[0]

    @property
    def views(self) -> list[Any]:
        return [e for e in self.events if e.name == EventName.PAGE_VIEW.value]

    @property
    def source(self) -> str:
        view = next(iter(self.views), None)
        return (view.referrer if view else None) or DIRECT

    @property
    def entry(self) -> str | None:
        view = next(iter(self.views), None)
        return view.path if view else None

    def has(self, *names: str) -> bool:
        return any(e.name in names for e in self.events)

    def matches(self, f: Filters) -> bool:
        attrs = next((e for e in self.events if e.device), self.first)
        return (
            (f.device is None or (attrs.device or "Unknown") == f.device)
            and (f.browser is None or (attrs.browser or "Unknown") == f.browser)
            and (f.os is None or (attrs.os or "Unknown") == f.os)
            and (f.region is None or (attrs.region or "Unknown") == f.region)
            and (f.country is None or country_name(attrs) == f.country)
            and (f.city is None or (place_city(attrs) or "Unknown") == f.city)
            and (f.source is None or self.source == f.source)
            and (f.page is None or any((v.path or "").startswith(f.page) for v in self.views))
        )


def _visits(rows: Iterable[Any]) -> list[_Visit]:
    grouped: dict[uuid.UUID, list[Any]] = {}
    for r in rows:
        grouped.setdefault(r.session_id or r.visitor_id, []).append(r)
    return [_Visit(events) for events in grouped.values()]


def _totals(db: Session, visits: list[_Visit], since: dt.datetime) -> Totals:
    rows = [e for v in visits for e in v.events]
    visitors = {r.visitor_id for r in rows}
    returning = (
        set(
            db.scalars(
                select(AnalyticsEvent.visitor_id)
                .where(AnalyticsEvent.occurred_at < since, AnalyticsEvent.visitor_id.in_(visitors))
                .distinct()
            )
        )
        if visitors
        else set()
    )
    sessions = [v for v in visits if v.first.session_id is not None]
    bounces = sum(1 for v in sessions if len(v.events) == 1)
    durations = [(v.events[-1].occurred_at - v.first.occurred_at).total_seconds() for v in sessions]
    return Totals(
        visitors=len(visitors),
        new_visitors=len(visitors - returning),
        sessions=len(visits),
        page_views=sum(1 for r in rows if r.name == EventName.PAGE_VIEW.value),
        downloads=sum(1 for r in rows if r.name in _DOWNLOADS),
        conversions=sum(1 for v in visits if v.has(*_CONVERSIONS)),
        bounce_rate=round(bounces / len(sessions), 3) if sessions else 0.0,
        average_duration=round(sum(durations) / len(durations), 1) if durations else 0.0,
    )


def _orders(db: Session, since: dt.datetime, until: dt.datetime) -> OrdersSummary:
    rows = db.execute(
        select(Order.product_id, Order.status, Order.amount).where(
            Order.created_at >= since, Order.created_at < until
        )
    ).all()
    paid = [r for r in rows if r.status in ("paid", "generating", "delivered")]
    revenue: Counter[str] = Counter()
    for r in paid:
        revenue[r.product_id] += r.amount
    return OrdersSummary(
        orders=len(rows),
        paid=len(paid),
        revenue=sum(r.amount for r in paid),
        refunded=sum(1 for r in rows if r.status == "refunded"),
        by_product=_top(r.product_id for r in rows),
        revenue_by_product=tuple(Count(label=k, value=v) for k, v in revenue.most_common()),
    )


def _countries(visits: Iterable[tuple["_Visit", Any]]) -> tuple[Country, ...]:
    people: dict[tuple[str, str], set[uuid.UUID]] = {}
    sessions: Counter[tuple[str, str]] = Counter()
    for visit, attrs in visits:
        found = place_country(attrs)
        if found is None:
            continue
        people.setdefault(found, set()).add(visit.first.visitor_id)
        sessions[found] += 1
    return tuple(
        sorted(
            (
                Country(code=code, name=name, visitors=len(seen), visits=sessions[(code, name)])
                for (code, name), seen in people.items()
            ),
            key=lambda c: (-c.visitors, -c.visits, c.name),
        )
    )


def _cities(visits: Iterable[tuple["_Visit", Any]]) -> tuple[City, ...]:
    people: dict[str, set[uuid.UUID]] = {}
    sessions: Counter[str] = Counter()
    where: dict[str, tuple[float, float]] = {}
    for visit, attrs in visits:
        name = place_city(attrs)
        if name is None or attrs.latitude is None or attrs.longitude is None:
            continue
        people.setdefault(name, set()).add(visit.first.visitor_id)
        sessions[name] += 1
        where.setdefault(name, (attrs.latitude, attrs.longitude))
    return tuple(
        sorted(
            (
                City(
                    name=name,
                    latitude=where[name][0],
                    longitude=where[name][1],
                    visitors=len(seen),
                    visits=sessions[name],
                )
                for name, seen in people.items()
            ),
            key=lambda c: (-c.visitors, -c.visits, c.name),
        )
    )


def dashboard(
    db: Session,
    start: dt.date,
    end: dt.date,
    zone: dt.tzinfo,
    filters: Filters | None = None,
) -> Dashboard:
    """Everything the admin dashboard shows for the days ``start``..``end`` (inclusive, in
    ``zone``), for the visits matching ``filters``, with the same numbers for the period just
    before. Counted in Python: a site of this size has at most a few hundred thousand events in a
    period, and the queries stay simple."""
    f = filters or Filters()
    since = dt.datetime.combine(start, dt.time(), zone)
    until = dt.datetime.combine(end + dt.timedelta(days=1), dt.time(), zone)
    everything = _visits(_load(db, since, until))
    visits = [v for v in everything if v.matches(f)]
    rows = [e for v in visits for e in v.events]
    totals = _totals(db, visits, since)

    length = until - since
    before = [v for v in _visits(_load(db, since - length, since)) if v.matches(f)]
    previous = _totals(db, before, since - length)

    views = [r for r in rows if r.name == EventName.PAGE_VIEW.value]
    downloads = [r for r in rows if r.name in _DOWNLOADS]

    per_day: dict[dt.date, tuple[set[uuid.UUID], list[int]]] = {}
    for day in range((end - start).days + 1):
        per_day[start + dt.timedelta(days=day)] = (set(), [0, 0, 0, 0])
    for v in visits:
        date = v.first.occurred_at.astimezone(zone).date()
        if date in per_day:
            per_day[date][1][2] += 1
            per_day[date][1][3] += v.has(*_CONVERSIONS)
    for r in rows:
        date = r.occurred_at.astimezone(zone).date()
        if date not in per_day:
            continue
        seen, counts = per_day[date]
        seen.add(r.visitor_id)
        counts[0] += r.name == EventName.PAGE_VIEW.value
        counts[1] += r.name in _DOWNLOADS

    hours = [0] * 24
    weekdays = [0] * 7
    for r in views:
        local = r.occurred_at.astimezone(zone)
        hours[local.hour] += 1
        weekdays[local.weekday()] += 1

    def attrs(v: _Visit) -> Any:
        return next((e for e in v.events if e.device), v.first)

    names = Counter(r.name for r in rows)
    return Dashboard(
        start=start,
        end=end,
        visitors=totals.visitors,
        new_visitors=totals.new_visitors,
        sessions=totals.sessions,
        page_views=len(views),
        pages_per_session=round(len(views) / totals.sessions, 1) if totals.sessions else 0.0,
        downloads=len(downloads),
        downloaders=len({r.visitor_id for r in downloads}),
        days=tuple(
            Day(
                date=d,
                visitors=len(seen),
                page_views=c[0],
                downloads=c[1],
                sessions=c[2],
                conversions=c[3],
            )
            for d, (seen, c) in per_day.items()
        ),
        features=tuple(
            sorted(
                (Count(label=label, value=names[e.value]) for e, label in FEATURES.items()),
                key=lambda c: -c.value,
            )
        ),
        downloads_by_report=_top(
            (
                r.detail if r.name == EventName.REPORT_DOWNLOAD.value else "Free chart"
                for r in downloads
            ),
        ),
        top_pages=_top((r.path for r in views), limit=15),
        referrers=_top((v.source for v in visits if v.views), blank=DIRECT),
        devices=_top(attrs(v).device for v in visits),
        browsers=_top(attrs(v).browser for v in visits),
        systems=_top(attrs(v).os for v in visits),
        regions=_top((attrs(v).region for v in visits), blank="Unknown"),
        totals=totals,
        previous=previous,
        funnel=(
            Count(label="Visits", value=len(visits)),
            Count(label="Used a free tool", value=sum(v.has(*_TOOLS) for v in visits)),
            Count(
                label="Saw their chart",
                value=sum(v.has(EventName.CHART_PREVIEW.value) for v in visits),
            ),
            Count(label="Downloaded a PDF", value=sum(v.has(*_DOWNLOADS) for v in visits)),
            Count(
                label="Ordered a report", value=sum(v.has(EventName.ORDER.value) for v in visits)
            ),
        ),
        hours=tuple(hours),
        weekdays=tuple(weekdays),
        entry_pages=_top((v.entry for v in visits if v.views), limit=10),
        languages=_top((attrs(v).language for v in visits), blank="Unknown"),
        countries=_countries((v, attrs(v)) for v in visits),
        cities=_cities((v, attrs(v)) for v in visits),
        orders=_orders(db, since, until),
        options=Options(
            devices=tuple(c.label for c in _top((attrs(v).device for v in everything), 20)),
            browsers=tuple(c.label for c in _top((attrs(v).browser for v in everything), 20)),
            systems=tuple(c.label for c in _top((attrs(v).os for v in everything), 20)),
            regions=tuple(c.label for c in _top((attrs(v).region for v in everything), 40)),
            countries=tuple(
                c.label for c in _top((country_name(attrs(v)) for v in everything), 60)
            ),
            cities=tuple(c.label for c in _top((place_city(attrs(v)) for v in everything), 60)),
            sources=tuple(
                c.label for c in _top((v.source for v in everything if v.views), 30, DIRECT)
            ),
            pages=tuple(c.label for c in _top((e.path for v in everything for e in v.views), 40)),
        ),
        filtered=f.active(),
    )
