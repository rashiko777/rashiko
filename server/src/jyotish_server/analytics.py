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
"""

import datetime as dt
import re
import uuid
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import Final
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from jyotish_server.db import AnalyticsEvent

RETENTION: Final = dt.timedelta(days=425)  # 14 months
SITE_HOSTS: Final = frozenset({"rashiko.com", "www.rashiko.com", "localhost", "127.0.0.1"})


class EventName(StrEnum):
    PAGE_VIEW = "page_view"
    CHART_PREVIEW = "chart_preview"
    PREVIEW_PDF = "preview_pdf"
    MILAN = "milan"
    PANCHANG = "panchang"
    ORDER = "order"
    REPORT_DOWNLOAD = "report_download"


BROWSER_EVENTS: Final = frozenset({EventName.PAGE_VIEW})
"""The only events the browser may send; the rest are recorded by the API itself."""

FEATURES: Final[dict[EventName, str]] = {
    EventName.CHART_PREVIEW: "Free chart (on screen)",
    EventName.PREVIEW_PDF: "Free chart (PDF download)",
    EventName.MILAN: "Kundli milan",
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


_DOWNLOADS: Final = (EventName.REPORT_DOWNLOAD.value, EventName.PREVIEW_PDF.value)


def _top(
    values: Iterable[str | None], limit: int = 10, blank: str = "Unknown"
) -> tuple[Count, ...]:
    counts = Counter(v or blank for v in values)
    return tuple(Count(label=k, value=v) for k, v in counts.most_common(limit))


def dashboard(db: Session, start: dt.date, end: dt.date, zone: dt.tzinfo) -> Dashboard:
    """Everything the admin dashboard shows for the days ``start``..``end`` (inclusive, in
    ``zone``). Counted in Python: a site of this size has at most a few hundred thousand events
    in a period, and the queries stay simple."""
    since = dt.datetime.combine(start, dt.time(), zone)
    until = dt.datetime.combine(end + dt.timedelta(days=1), dt.time(), zone)
    rows = db.execute(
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
            AnalyticsEvent.detail,
        ).where(AnalyticsEvent.occurred_at >= since, AnalyticsEvent.occurred_at < until)
    ).all()
    visitors = {r.visitor_id for r in rows}
    returning = set(
        db.scalars(
            select(AnalyticsEvent.visitor_id)
            .where(AnalyticsEvent.occurred_at < since, AnalyticsEvent.visitor_id.in_(visitors))
            .distinct()
        )
        if visitors
        else ()
    )
    views = [r for r in rows if r.name == EventName.PAGE_VIEW.value]
    sessions = {r.session_id for r in rows if r.session_id is not None}
    downloads = [r for r in rows if r.name in _DOWNLOADS]

    per_day: dict[dt.date, tuple[set[uuid.UUID], list[int]]] = {}
    for day in range((end - start).days + 1):
        per_day[start + dt.timedelta(days=day)] = (set(), [0, 0])
    for r in rows:
        date = r.occurred_at.astimezone(zone).date()
        if date not in per_day:
            continue
        seen, counts = per_day[date]
        seen.add(r.visitor_id)
        counts[0] += r.name == EventName.PAGE_VIEW.value
        counts[1] += r.name in _DOWNLOADS

    # The first page of each session: where visitors came from.
    first_view: dict[uuid.UUID, tuple[dt.datetime, str | None]] = {}
    for r in views:
        key = r.session_id or r.visitor_id
        if key not in first_view or r.occurred_at < first_view[key][0]:
            first_view[key] = (r.occurred_at, r.referrer)
    session_devices = {r.session_id or r.visitor_id: r for r in rows}

    names = Counter(r.name for r in rows)
    return Dashboard(
        start=start,
        end=end,
        visitors=len(visitors),
        new_visitors=len(visitors - returning),
        sessions=len(sessions),
        page_views=len(views),
        pages_per_session=round(len(views) / len(sessions), 1) if sessions else 0.0,
        downloads=len(downloads),
        downloaders=len({r.visitor_id for r in downloads}),
        days=tuple(
            Day(date=d, visitors=len(seen), page_views=c[0], downloads=c[1])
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
        referrers=_top((ref for _, ref in first_view.values()), blank="Direct or unknown"),
        devices=_top(r.device for r in session_devices.values()),
        browsers=_top(r.browser for r in session_devices.values()),
        systems=_top(r.os for r in session_devices.values()),
        regions=_top((r.region for r in session_devices.values()), blank="Unknown"),
    )
