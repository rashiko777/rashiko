"""The free on-site preview: the Rasi chart, Lagna, Moon sign, nakshatra, current dasha and a
short personality reading (the Lagna, Moon sign and Moon nakshatra texts of the rule set),
also as a one-off PDF. Computed on request and returned; nothing is stored or logged (no name or
email is asked for)."""

import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from jyotish_engine.chrono import load_zone
from jyotish_engine.domain import Graha
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.facts import ChartFacts, build_chart_facts
from jyotish_engine.profile import CalculationProfile
from jyotish_interpret.chart import ChartView as RuleChart
from jyotish_interpret.findings import find
from jyotish_interpret.rules import RuleSet
from jyotish_server.charts import chart_data, north_indian_svg, south_indian_svg
from jyotish_server.db import Place
from jyotish_server.orders import OrderError
from jyotish_server.orders.requests import EARLIEST_BIRTH
from jyotish_server.orders.service import check_birth
from jyotish_server.reports import format as fmt
from jyotish_server.reports.chapters import passage
from jyotish_server.reports.config import KundliConfig
from jyotish_server.reports.methodology import methodology
from jyotish_server.sky import SKY_STYLE, SkyBody, sky_bodies
from jyotish_server.tools.signs import Detail, sign_details


class PreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    birth_date: dt.date
    birth_time: dt.time
    geonames_id: int = Field(gt=0)
    fold: Literal[0, 1] | None = None
    chart_style: Literal["north", "south"] = "north"

    @field_validator("birth_date")
    @classmethod
    def _supported_date(cls, value: dt.date) -> dt.date:
        if value < EARLIEST_BIRTH:
            raise ValueError(f"birth dates before {EARLIEST_BIRTH.year} are not supported")
        return value

    @field_validator("birth_time")
    @classmethod
    def _naive_time(cls, value: dt.time) -> dt.time:
        if value.tzinfo is not None:
            raise ValueError("give the local clock time without a time zone")
        return value.replace(microsecond=0)


class PreviewDasha(BaseModel):
    model_config = ConfigDict(frozen=True)

    mahadasha: str
    antardasha: str
    until: str
    """When the current antardasha ends (local date of the birth place)."""


class Reading(BaseModel):
    model_config = ConfigDict(frozen=True)

    heading: str
    paragraphs: tuple[str, ...]
    topic: Literal["lagna", "moon-sign", "moon-nakshatra", ""] = ""
    """Which reading it is: the Lagna's, the Moon sign's or the birth nakshatra's."""


class ChartPreview(BaseModel):
    model_config = ConfigDict(frozen=True)

    place: str
    birth: str
    """e.g. "11 Oct 2002, 22:10:00" (local time of the birth place)."""
    lagna: str
    moon_sign: str
    moon_nakshatra: str
    """e.g. "Mula, pada 2"."""
    sun_sign: str
    dasha: PreviewDasha | None
    personality: tuple[Reading, ...]
    """Lagna, Moon sign and Moon nakshatra, in that order (whatever the rule set provides)."""
    details: tuple[Detail, ...] = ()
    """'Know your signs': Moon sign, nakshatra, name letters, Sun signs, Manglik, Sade Sati..."""
    svg: str
    bodies: tuple[SkyBody, ...] = ()
    """The Lagna and grahas at birth, for drawing the chart on the website."""


PERSONALITY: tuple[tuple[str, Literal["lagna", "moon-sign", "moon-nakshatra"]], ...] = (
    ("lagna-", "lagna"),
    ("moon-sign-", "moon-sign"),
    ("moon-nakshatra-", "moon-nakshatra"),
)
"""The rules a personality reading is drawn from, in reading order."""


def personality_readings(rule_set: RuleSet, facts: ChartFacts) -> tuple[Reading, ...]:
    found = find(rule_set, RuleChart.from_facts(facts)).findings
    readings = []
    for prefix, topic in PERSONALITY:
        for finding in (f for f in found if f.rule_id.startswith(prefix)):
            text = passage(finding)
            readings.append(Reading(heading=text.heading, paragraphs=text.paragraphs, topic=topic))
    return tuple(readings)


def build_preview(
    session: Session,
    request: PreviewRequest,
    *,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    rule_set: RuleSet,
    now: dt.datetime,
) -> ChartPreview:
    place = session.get(Place, request.geonames_id)
    if place is None:
        raise OrderError("unknown_place", "Please choose the birth place from the list.")
    birth = check_birth(request.birth_date, request.birth_time, request.fold, place, now)
    facts = build_chart_facts(birth, profile, ephemeris, as_of=now, with_transits=True)
    planets = facts.planet_table.planets
    moon = planets[Graha.MOON]
    current = facts.vimshottari.current
    dasha = None
    zone = load_zone(place.timezone)
    if len(current) >= 2:
        dasha = PreviewDasha(
            mahadasha=current[0].lord.value,
            antardasha=current[1].lord.value,
            until=fmt.date(current[1].end.astimezone(zone).date()),
        )
    draw = north_indian_svg if request.chart_style == "north" else south_indian_svg
    return ChartPreview(
        place=place.label,
        birth=f"{fmt.date(request.birth_date)}, {request.birth_time.isoformat()}",
        lagna=facts.planet_table.lagna.rashi.english,
        moon_sign=moon.rashi.english,
        moon_nakshatra=f"{moon.nakshatra.english}, pada {moon.pada}",
        sun_sign=planets[Graha.SUN].rashi.english,
        dasha=dasha,
        personality=personality_readings(rule_set, facts),
        details=sign_details(facts, now, zone),
        svg=draw(chart_data(facts, title="Rasi (D1)"), SKY_STYLE),
        bodies=sky_bodies(facts, ephemeris),
    )


class PreviewDocument(BaseModel):
    """The preview as a one-page PDF, plus the calculation page every report ends with."""

    model_config = ConfigDict(frozen=True)

    preview: ChartPreview
    facts_rows: tuple[tuple[str, str], ...]
    methodology: tuple[tuple[str, str], ...]
    methodology_note: str
    disclaimer: str
    footer: str


def preview_document(
    preview: ChartPreview, profile: CalculationProfile, config: KundliConfig, now: dt.datetime
) -> PreviewDocument:
    d = preview.dasha
    rows = [
        ("Born", f"{preview.birth}, {preview.place}"),
        ("Lagna (ascendant)", preview.lagna),
        ("Moon sign (rashi)", preview.moon_sign),
        ("Birth nakshatra", preview.moon_nakshatra),
        ("Sun sign", preview.sun_sign),
    ]
    if d:
        rows.append(
            ("Running now", f"{d.mahadasha} mahadasha, {d.antardasha} antardasha until {d.until}")
        )
    return PreviewDocument(
        preview=preview,
        facts_rows=tuple(rows),
        methodology=methodology(profile),
        methodology_note=config.methodology_note,
        disclaimer=config.disclaimer,
        footer=f"Prepared {fmt.date(now.date())}",
    )
