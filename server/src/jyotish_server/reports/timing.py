"""Timing pages: Saturn's periods from the Moon (Sade Sati and dhaiya), the year ahead (dasha
periods and the slow planets' transits, with readings) and the slow planets over the next years.

They need the chart's transits (``build_chart_facts(..., with_transits=True)``); without them
the pages are left out. Wording lives in ``timing.yaml``.
"""

import datetime as dt
from collections.abc import Mapping
from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import julian_day_ut, utc_from_julian_day
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import ChartFacts
from jyotish_engine.transits import Phase, SaturnKind, SaturnPeriod, SignSpan, house_from
from jyotish_engine.vimshottari import DashaPeriod
from jyotish_interpret.periods import TRANSIT_PLANETS, transit_text
from jyotish_server.reports import format as fmt
from jyotish_server.reports.chart_readings import chart_readings
from jyotish_server.reports.dasha_readings import placement
from jyotish_server.reports.tables import Row, Table

_FROZEN = ConfigDict(frozen=True, extra="forbid")
YEAR = 365.25


class TimingTexts(BaseModel):
    model_config = _FROZEN

    saturn_intro: str
    year_intro: str
    years_intro: str
    timeline_intro: str


@cache
def timing_texts() -> TimingTexts:
    data = yaml.safe_load((Path(__file__).parent / "timing.yaml").read_text(encoding="utf-8"))
    return TimingTexts.model_validate(data)


class SaturnPeriods(BaseModel):
    model_config = _FROZEN

    intro: str
    status: str
    """Whether one is running now, or when the next begins."""
    table: Table
    phases: tuple[tuple[str, str], ...] = ()
    """What each phase is like, and which house of the chart its sign is."""


class TransitReading(BaseModel):
    model_config = _FROZEN

    title: str
    dates: str
    where: str
    text: str
    running: bool


class DashaLine(BaseModel):
    model_config = _FROZEN

    title: str
    dates: str
    placement: str
    running: bool


class YearAhead(BaseModel):
    model_config = _FROZEN

    intro: str
    span: str
    dashas: tuple[DashaLine, ...]
    pratyantars: Table
    transits: tuple[TransitReading, ...]


class SlowPlanets(BaseModel):
    model_config = _FROZEN

    intro: str
    table: Table


def _ordinal(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def _day(jd: float, zone: dt.tzinfo) -> str:
    return fmt.date(_local(jd, zone))


def _local(jd: float, zone: dt.tzinfo) -> dt.date:
    return utc_from_julian_day(jd).astimezone(zone).date()


def _range(start: float, end: float, zone: dt.tzinfo, facts: ChartFacts) -> str:
    begin = "birth" if start <= facts.birth.jd_ut + 1e-6 else _day(start, zone)
    return f"{begin} to {_day(end, zone)}"


_PHASE_WORDS = {Phase.RISING: "rising phase", Phase.PEAK: "peak phase",
                Phase.SETTING: "setting phase", Phase.SINGLE: ""}  # fmt: skip


def _describe(period: SaturnPeriod) -> str:
    return {
        SaturnKind.SADE_SATI: "Sade Sati",
        SaturnKind.KANTAKA: "Kantaka Shani (Saturn 4th from the Moon)",
        SaturnKind.ASHTAMA: "Ashtama Shani (Saturn 8th from the Moon)",
    }[period.kind]


def _phase_guide(facts: ChartFacts, lagna_known: bool) -> tuple[tuple[str, str], ...]:
    texts = chart_readings().saturn_phases
    moon = facts.planet_table.planets[Graha.MOON].rashi
    lagna = facts.planet_table.lagna.rashi
    guide = []
    for heading, from_moon, text in (
        ("Sade Sati: the rising phase", 12, texts.rising),
        ("Sade Sati: the peak", 1, texts.peak),
        ("Sade Sati: the setting phase", 2, texts.setting),
        ("Kantaka Shani", 4, texts.kantaka),
        ("Ashtama Shani", 8, texts.ashtama),
    ):
        sign = Rashi((int(moon) + from_moon - 1) % 12)
        body = " ".join(text.split())
        if lagna_known:
            house = (int(sign) - int(lagna)) % 12 + 1
            body += " " + " ".join(texts.in_house.split()).format(
                house=_ordinal(house), topics=chart_readings().house_topics[house]
            )
        guide.append((f"{heading} (Saturn in {sign.english})", body))
    return tuple(guide)


def saturn_periods(
    facts: ChartFacts, zone: dt.tzinfo, now: dt.datetime, *, lagna_known: bool = True
) -> SaturnPeriods | None:
    transits = facts.transits
    if transits is None:
        return None
    jd_now = julian_day_ut(now)
    rows = []
    running: SaturnPeriod | None = None
    upcoming: SaturnPeriod | None = None
    for period in transits.saturn_periods:
        is_now = period.contains(jd_now)
        if is_now:
            running = period
        elif upcoming is None and period.start_jd > jd_now:
            upcoming = period
        signs = "; ".join(
            f"{p.span.sign.english}"
            + (f" ({_PHASE_WORDS[p.phase]})" if p.phase is not Phase.SINGLE else "")
            + f" {_range(p.span.start_jd, p.span.end_jd, zone, facts)}"
            for p in period.phases
        )
        rows.append(
            Row(
                cells=(
                    period.kind.value,
                    _range(period.start_jd, period.end_jd, zone, facts),
                    signs,
                ),
                highlight=is_now,
            )
        )
    moon = transits.moon_sign.english
    if running is not None:
        stay = next(p for p in running.phases if p.span.contains(jd_now))
        phase = f", the {_PHASE_WORDS[stay.phase]}" if stay.phase is not Phase.SINGLE else ""
        status = (
            f"Running now: {_describe(running)}. Saturn is in {stay.span.sign.english}, the "
            f"{_ordinal(stay.house_from_moon)} sign from your Moon sign ({moon}){phase}, until "
            f"{_day(stay.span.end_jd, zone)}; the whole period runs "
            f"{_range(running.start_jd, running.end_jd, zone, facts)}."
        )
    else:
        status = f"Neither Sade Sati nor Saturn's dhaiya is running now (your Moon sign is {moon})."
        if upcoming is not None:
            status += (
                f" Next: {_describe(upcoming)}, "
                f"{_range(upcoming.start_jd, upcoming.end_jd, zone, facts)}."
            )
    return SaturnPeriods(
        intro=timing_texts().saturn_intro,
        status=status,
        table=Table(
            title="Saturn's periods from your Moon sign",
            header=("Period", "Dates", "Saturn's signs"),
            rows=tuple(rows),
        ),
        phases=_phase_guide(facts, lagna_known),
    )


def _overlaps(start: float, end: float, lo: float, hi: float) -> bool:
    return start < hi and end > lo


def _where(facts: ChartFacts, span: SignSpan, *, lagna_known: bool = True) -> str:
    transits = facts.transits
    assert transits is not None
    from_moon = house_from(span.sign, transits.moon_sign)
    if not lagna_known:
        return f"In {span.sign.english}: the {_ordinal(from_moon)} sign from your Moon."
    from_lagna = house_from(span.sign, facts.planet_table.lagna.rashi)
    return (
        f"In {span.sign.english}: the {_ordinal(from_moon)} sign from your Moon and your "
        f"{_ordinal(from_lagna)} house from the Lagna."
    )


def year_ahead(
    facts: ChartFacts,
    zone: dt.tzinfo,
    now: dt.datetime,
    texts: Mapping[str, str] | None = None,
    *,
    lagna_known: bool = True,
) -> YearAhead | None:
    """Without the birth time the dashas are left out (they need the Moon's exact degree)."""
    transits = facts.transits
    if transits is None:
        return None
    lo = julian_day_ut(now)
    hi = lo + YEAR
    vim = facts.vimshottari

    def within(periods: tuple[DashaPeriod, ...]) -> list[DashaPeriod]:
        return [p for p in periods if _overlaps(p.start_jd, p.end_jd, lo, hi)]

    dashas = tuple(
        DashaLine(
            title=f"{a.path[0].value}-{a.lord.value}",
            dates=f"{_day(a.start_jd, zone)} to {_day(a.end_jd, zone)}",
            placement=placement(facts, a.lord, sub=True),
            running=a.start_jd <= lo < a.end_jd,
        )
        for a in within(vim.antardashas)
        if lagna_known
    )
    pratyantars = Table(
        title="Shorter periods (pratyantar dashas) in the coming year",
        header=("Period", "From", "To"),
        rows=tuple(
            Row(
                cells=(
                    "-".join(g.value for g in p.path),
                    _day(p.start_jd, zone),
                    _day(p.end_jd, zone),
                ),
                highlight=p.start_jd <= lo < p.end_jd,
            )
            for p in within(vim.pratyantardashas)
            if lagna_known
        ),
    )
    readings = []
    for planet in TRANSIT_PLANETS:
        for span in transits.spans[planet]:
            if not _overlaps(span.start_jd, span.end_jd, lo, hi):
                continue
            house = house_from(span.sign, transits.moon_sign)
            readings.append(
                TransitReading(
                    title=f"{_name(planet)} in {span.sign.english}",
                    dates=f"{_day(max(span.start_jd, lo), zone)} to {_day(span.end_jd, zone)}"
                    if span.start_jd > lo
                    else f"until {_day(span.end_jd, zone)}",
                    where=_where(facts, span, lagna_known=lagna_known),
                    text=transit_text(planet, house, texts),
                    running=span.contains(lo),
                )
            )
    return YearAhead(
        intro=timing_texts().year_intro,
        span=f"{fmt.date(now.astimezone(zone).date())} to {_day(hi, zone)}",
        dashas=dashas,
        pratyantars=pratyantars,
        transits=tuple(readings),
    )


def _name(g: Graha) -> str:
    return f"The {g.value}" if g in (Graha.SUN, Graha.MOON) else g.value


def slow_planets(
    facts: ChartFacts, zone: dt.tzinfo, now: dt.datetime, years: int, *, lagna_known: bool = True
) -> SlowPlanets | None:
    transits = facts.transits
    if transits is None or years <= 0:
        return None
    lo = julian_day_ut(now)
    hi = lo + years * YEAR
    rows = []
    for planet in TRANSIT_PLANETS:
        for span in transits.spans[planet]:
            if not _overlaps(span.start_jd, span.end_jd, lo, hi):
                continue
            rows.append(
                Row(
                    cells=(
                        planet.value,
                        span.sign.english + (" (R)" if span.retrograde_entry else ""),
                        "now" if span.start_jd <= lo else _day(span.start_jd, zone),
                        _day(span.end_jd, zone),
                        _ordinal(house_from(span.sign, transits.moon_sign)),
                        *(
                            (_ordinal(house_from(span.sign, facts.planet_table.lagna.rashi)),)
                            if lagna_known
                            else ()
                        ),
                    ),
                    highlight=span.contains(lo),
                )
            )
    return SlowPlanets(
        intro=timing_texts().years_intro.format(years=years),
        table=Table(
            title=f"Saturn, Jupiter, Rahu and Ketu: the next {years} years",
            header=(
                "Planet",
                "Sign",
                "From",
                "To",
                "From Moon",
                *(("From Lagna",) if lagna_known else ()),
            ),
            rows=tuple(rows),
        ),
    )
