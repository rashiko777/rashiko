"""Insights: one part of a person's chart at a time, on the website, from the birth details
alone (the menu's Dasha, Yogas, Transits and Divisional charts, and the Free Kundali's chart
pages and Sade Sati calculator). The same calculations and
readings as the reports; computed on request and returned, nothing stored."""

import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from jyotish_engine.chrono import load_zone, utc_from_julian_day
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.facts import ChartFacts, build_chart_facts
from jyotish_engine.profile import CalculationProfile
from jyotish_engine.transits import PHASE_OF_HOUSE, Phase, house_from
from jyotish_interpret.chart import ChartView
from jyotish_interpret.findings import find
from jyotish_interpret.periods import TRANSIT_PLANETS, transit_text
from jyotish_interpret.rules import Kind, RuleSet
from jyotish_server.db import Place
from jyotish_server.orders import OrderError
from jyotish_server.orders.catalog import SkyPlace
from jyotish_server.orders.service import check_birth
from jyotish_server.preview import PreviewRequest, Reading, personality_readings
from jyotish_server.reports import format as fmt
from jyotish_server.reports.chapters import passage
from jyotish_server.reports.citations import public_citation
from jyotish_server.reports.config import kundli_config
from jyotish_server.reports.dasha_readings import PeriodReading, dasha_readings
from jyotish_server.reports.manglik import ManglikCheck, manglik_check
from jyotish_server.reports.timing import TransitReading, year_ahead
from jyotish_server.sky import SkyBody, sky_bodies, sky_now
from jyotish_server.tools.horoscope.vedic import GOOD_HOUSES, vedic_texts
from jyotish_server.tools.signs import Detail, sade_sati, sign_details

_FROZEN = ConfigDict(frozen=True)

InsightKind = Literal[
    "dasha", "yogas", "transits", "divisional-charts", "manglik", "chart", "sade-sati"
]


class Subject(BaseModel):
    """Whose chart: shown at the top of every insight."""

    model_config = _FROZEN

    birth: str
    place: str
    lagna: str
    moon_sign: str
    moon_nakshatra: str


class DashaInsight(BaseModel):
    model_config = _FROZEN

    subject: Subject
    running: tuple[str, ...]
    """The main period, sub-period and sub-sub-period running now, e.g. ("Saturn", "Rahu",
    "Venus")."""
    until: tuple[str, ...]
    """When each of them ends (local date of the birth place)."""
    periods: tuple[PeriodReading, ...]
    """Every main period of the life, each with its sub-periods, read for this chart."""


class YogaReading(BaseModel):
    model_config = _FROZEN

    name: str
    kind: Literal["yoga", "dosha"]
    paragraphs: tuple[str, ...]
    source: str


class YogasInsight(BaseModel):
    model_config = _FROZEN

    subject: Subject
    yogas: tuple[YogaReading, ...]
    doshas: tuple[YogaReading, ...]
    manglik: ManglikCheck


class ManglikInsight(BaseModel):
    model_config = _FROZEN

    subject: Subject
    manglik: ManglikCheck


class PlanetNow(BaseModel):
    model_config = _FROZEN

    planet: str
    sign: str
    retrograde: bool
    from_moon: int
    """House counted from the natal Moon sign (gochara)."""
    from_lagna: int
    favourable: bool
    """In one of the planet's good houses from the Moon (the classical gochara table)."""
    text: str


class TransitsInsight(BaseModel):
    model_config = _FROZEN

    subject: Subject
    date: str
    planets: tuple[PlanetNow, ...]
    sade_sati: Detail
    slow: tuple[TransitReading, ...]
    """Saturn, Jupiter, Rahu and Ketu over the next twelve months, read from the Moon."""


class VargaChart(BaseModel):
    model_config = _FROZEN

    division: int
    title: str
    note: str | None
    bodies: tuple[SkyBody, ...]
    """The Lagna and grahas, each placed in its sign of this chart (the middle of the sign:
    a divisional chart has signs, not degrees)."""


class VargasInsight(BaseModel):
    model_config = _FROZEN

    subject: Subject
    charts: tuple[VargaChart, ...]


class ChartInsight(BaseModel):
    """The birth chart itself: the planets' positions, the signs and the nakshatra, with the
    personality readings (the Free Kundali's chart, positions, Lagna, Rashi, nakshatra pages)."""

    model_config = _FROZEN

    subject: Subject
    sun_sign: str
    bodies: tuple[SkyBody, ...]
    details: tuple[Detail, ...]
    personality: tuple[Reading, ...]


class SaturnStay(BaseModel):
    model_config = _FROZEN

    phase: str
    """"Rising", "Peak", "Setting" (Sade Sati), or "Whole period" (a dhaiya)."""
    sign: str
    house_from_moon: int
    start: str
    end: str
    retrograde_return: bool
    """Saturn came back into this sign moving backwards."""


class SaturnSpell(BaseModel):
    model_config = _FROZEN

    kind: str
    """"Sade Sati", "Kantaka Shani" or "Ashtama Shani"."""
    start: str
    end: str
    start_year: int
    end_year: int
    age_from: int
    age_to: int
    when: Literal["past", "now", "future"]
    stays: tuple[SaturnStay, ...]


class SadeSatiInsight(BaseModel):
    """Every Sade Sati and dhaiya of a life (a century from birth), from the Moon sign."""

    model_config = _FROZEN

    subject: Subject
    now: Detail
    signs: tuple[str, str, str]
    """The 12th, 1st and 2nd signs from the Moon: Saturn in these makes the Sade Sati."""
    periods: tuple[SaturnSpell, ...]


_PHASE_WORD = {Phase.RISING: "Rising", Phase.PEAK: "Peak", Phase.SETTING: "Setting"}


def sade_sati_insight(
    facts: ChartFacts, subject: Subject, zone: dt.tzinfo, now: dt.datetime
) -> SadeSatiInsight:
    transits = facts.transits
    if transits is None:
        raise ValueError("Sade Sati needs the chart's transits (with_transits=True)")
    born = facts.input.local_date
    moon = facts.planet_table.planets[Graha.MOON].rashi

    def local(jd: float) -> dt.date:
        return utc_from_julian_day(jd).astimezone(zone).date()

    def age(day: dt.date) -> int:
        return day.year - born.year - ((day.month, day.day) < (born.month, born.day))

    today = now.astimezone(zone).date()
    periods = []
    for p in transits.saturn_periods:
        start, end = local(p.start_jd), local(p.end_jd)
        when: Literal["past", "now", "future"] = (
            "past" if end <= today else "now" if start <= today else "future"
        )
        stays = tuple(
            SaturnStay(
                phase=_PHASE_WORD.get(s.phase, "Whole period"),
                sign=s.span.sign.english,
                house_from_moon=s.house_from_moon,
                start=fmt.date(local(s.span.start_jd)),
                end=fmt.date(local(s.span.end_jd)),
                retrograde_return=s.span.retrograde_entry,
            )
            for s in p.phases
        )
        periods.append(
            SaturnSpell(
                kind=p.kind.value,
                start=fmt.date(start),
                end=fmt.date(end),
                start_year=start.year,
                end_year=end.year,
                age_from=max(0, age(start)),
                age_to=age(end),
                when=when,
                stays=stays,
            )
        )
    houses = sorted(PHASE_OF_HOUSE, key=lambda h: (h != 12, h))
    signs = tuple(Rashi((int(moon) + h - 1) % 12).english for h in houses)
    assert len(signs) == 3
    return SadeSatiInsight(
        subject=subject,
        now=sade_sati(facts, now, zone),
        signs=(signs[0], signs[1], signs[2]),
        periods=tuple(periods),
    )


def _facts(
    session: Session,
    request: PreviewRequest,
    *,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    now: dt.datetime,
) -> tuple[ChartFacts, Place]:
    place = session.get(Place, request.geonames_id)
    if place is None:
        raise OrderError("unknown_place", "Please choose the birth place from the list.")
    birth = check_birth(request.birth_date, request.birth_time, request.fold, place, now)
    return build_chart_facts(birth, profile, ephemeris, as_of=now, with_transits=True), place


def _subject(facts: ChartFacts, request: PreviewRequest, place: Place) -> Subject:
    moon = facts.planet_table.planets[Graha.MOON]
    return Subject(
        birth=f"{fmt.date(request.birth_date)}, {request.birth_time.isoformat()}",
        place=place.label,
        lagna=facts.planet_table.lagna.rashi.english,
        moon_sign=moon.rashi.english,
        moon_nakshatra=f"{moon.nakshatra.english}, pada {moon.pada}",
    )


def dasha_insight(
    facts: ChartFacts, subject: Subject, zone: dt.tzinfo, rules: RuleSet
) -> DashaInsight:
    current = facts.vimshottari.current
    return DashaInsight(
        subject=subject,
        running=tuple(p.lord.value for p in current),
        until=tuple(fmt.date(p.end.astimezone(zone).date()) for p in current),
        periods=dasha_readings(facts, zone, texts=rules.texts),
    )


def yogas_insight(facts: ChartFacts, subject: Subject, rules: RuleSet) -> YogasInsight:
    view = ChartView.from_facts(facts)
    found = find(rules, view).findings

    def reading(kind: Kind) -> tuple[YogaReading, ...]:
        return tuple(
            YogaReading(
                name=f.name,
                kind="yoga" if kind is Kind.YOGA else "dosha",
                paragraphs=passage(f).paragraphs,
                source=public_citation(f.source),
            )
            for f in found
            if f.kind is kind
        )

    return YogasInsight(
        subject=subject,
        yogas=reading(Kind.YOGA),
        doshas=reading(Kind.DOSHA),
        manglik=manglik_check(view),
    )


def transits_insight(
    facts: ChartFacts,
    subject: Subject,
    zone: dt.tzinfo,
    rules: RuleSet,
    *,
    sky_place: SkyPlace,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    now: dt.datetime,
) -> TransitsInsight:
    moon_sign = facts.planet_table.planets[Graha.MOON].rashi
    lagna = facts.planet_table.lagna.rashi
    sky = sky_now(sky_place, now, ephemeris, profile)
    lines = vedic_texts().planets
    planets = []
    for body in sky.bodies:
        if body.name == "Lagna":
            continue
        g = Graha(body.name)
        sign = Rashi(int(body.longitude // 30))
        house = house_from(sign, moon_sign)
        text = (
            transit_text(g, house, rules.texts)
            if g in TRANSIT_PLANETS or g is Graha.MOON
            else lines[g][house]
        )
        planets.append(
            PlanetNow(
                planet=g.value,
                sign=sign.english,
                retrograde=body.retrograde,
                from_moon=house,
                from_lagna=house_from(sign, lagna),
                favourable=house in GOOD_HOUSES[g],
                text=text[0].upper() + text[1:],
            )
        )
    ahead = year_ahead(facts, zone, now, rules.texts)
    return TransitsInsight(
        subject=subject,
        date=fmt.date(now.astimezone(zone).date()),
        planets=tuple(planets),
        sade_sati=sade_sati(facts, now, zone),
        slow=ahead.transits if ahead else (),
    )


def vargas_insight(facts: ChartFacts, subject: Subject) -> VargasInsight:
    config = kundli_config()
    specs = [
        (1, "Rasi (D1): the birth chart", None),
        (9, "Navamsa (D9): marriage, dharma and the strength of each planet", None),
        *((c.division, c.title, c.note) for c in config.divisional_charts),
    ]
    retro = {g.value: row.retrograde for g, row in facts.planet_table.planets.items()}
    charts = []
    for division, title, note in specs:
        signs = facts.vargas[division]
        bodies = tuple(
            SkyBody(
                name=name,
                longitude=int(sign) * 30 + 15.0,
                sign=sign.english,
                degree=15.0,
                nakshatra="",
                pada=1,
                retrograde=retro.get(name, False),
            )
            for name, sign in signs.items()
        )
        charts.append(VargaChart(division=division, title=title, note=note, bodies=bodies))
    return VargasInsight(subject=subject, charts=tuple(charts))


def build_insight(
    session: Session,
    kind: InsightKind,
    request: PreviewRequest,
    *,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    rules: RuleSet,
    sky_place: SkyPlace,
    now: dt.datetime,
) -> (
    DashaInsight
    | YogasInsight
    | TransitsInsight
    | VargasInsight
    | ManglikInsight
    | ChartInsight
    | SadeSatiInsight
):
    facts, place = _facts(session, request, ephemeris=ephemeris, profile=profile, now=now)
    subject = _subject(facts, request, place)
    zone = load_zone(place.timezone)
    if kind == "dasha":
        return dasha_insight(facts, subject, zone, rules)
    if kind == "yogas":
        return yogas_insight(facts, subject, rules)
    if kind == "chart":
        return ChartInsight(
            subject=subject,
            sun_sign=facts.planet_table.planets[Graha.SUN].rashi.english,
            bodies=sky_bodies(facts, ephemeris),
            details=sign_details(facts, now, zone),
            personality=personality_readings(rules, facts),
        )
    if kind == "sade-sati":
        return sade_sati_insight(facts, subject, zone, now)
    if kind == "manglik":
        return ManglikInsight(subject=subject, manglik=manglik_check(ChartView.from_facts(facts)))
    if kind == "transits":
        return transits_insight(
            facts, subject, zone, rules,
            sky_place=sky_place, ephemeris=ephemeris, profile=profile, now=now,
        )  # fmt: skip
    return vargas_insight(facts, subject)
