"""The ten-year timeline of the Life + Timeline report: year by year, what changes and when.

Each year lists, in date order: the dasha sub-periods that begin (with their reading), the slow
planets' sign changes (with the transit reading and, for Saturn and Jupiter, the Ashtakavarga score
of the sign they enter), the start and phases of Sade Sati and Saturn's dhaiya, and Jupiter's and
Saturn's returns to their birth signs. A one-page overview table comes first.

Needs the chart's transits; without a birth time the dashas and Ashtakavarga (which need the
Lagna and the Moon's exact degree) are left out. Wording lives in ``timing.yaml``.
"""

import datetime as dt
from collections.abc import Mapping

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import julian_day_ut, utc_from_julian_day
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import ChartFacts
from jyotish_engine.transits import Phase, SaturnKind, SignSpan, house_from
from jyotish_interpret.periods import TRANSIT_PLANETS, antar_text, transit_text
from jyotish_server.reports import format as fmt
from jyotish_server.reports.dasha_readings import placement
from jyotish_server.reports.tables import Row, Table
from jyotish_server.reports.timing import timing_texts

_FROZEN = ConfigDict(frozen=True, extra="forbid")
YEAR = 365.25
_ORDER = {"dasha": 0, "saturn": 1, "transit": 2, "return": 3}


class TimelineEvent(BaseModel):
    model_config = _FROZEN

    date: str
    title: str
    where: str | None = None
    """Where the planet stands, or which houses the period's lord touches."""
    text: str | None = None
    score: str | None = None
    """For Saturn and Jupiter: the Ashtakavarga score of the sign entered."""
    kind: str
    jd: float


class TimelineYear(BaseModel):
    model_config = _FROZEN

    title: str
    dates: str
    running: str
    """What is in force as the year begins."""
    events: tuple[TimelineEvent, ...]
    pratyantars: Table | None


class Timeline(BaseModel):
    model_config = _FROZEN

    intro: str
    overview: Table
    years: tuple[TimelineYear, ...]


def _ordinal(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def _day(jd: float, zone: dt.tzinfo) -> str:
    return fmt.date(utc_from_julian_day(jd).astimezone(zone).date())


def ashtakavarga_score(facts: ChartFacts, planet: Graha, sign: Rashi) -> str | None:
    """Saturn and Jupiter in transit: the points their own Ashtakavarga gives the sign (out of
    8; more than 4 is favourable, classically) and the sign's total (28 or more is good)."""
    if planet not in (Graha.SATURN, Graha.JUPITER):
        return None
    own = facts.ashtakavarga.bav[planet][int(sign)]
    total = facts.ashtakavarga.sav[int(sign)]
    verdict = "favourable" if own >= 5 else "average" if own == 4 else "less supportive"
    return (
        f"Ashtakavarga: {planet.value}'s own chart gives {sign.english} {own} of 8 points "
        f"({verdict}); the sign has {total} points in all"
        f"{' (above average)' if total >= 28 else ' (below average)'}."
    )


def _transit_events(
    facts: ChartFacts,
    zone: dt.tzinfo,
    lo: float,
    hi: float,
    texts: Mapping[str, str] | None,
    lagna_known: bool,
) -> list[TimelineEvent]:
    transits = facts.transits
    assert transits is not None
    events = []
    explained: set[tuple[Graha, Rashi]] = set()
    natal = {g: facts.planet_table.planets[g].rashi for g in (Graha.JUPITER, Graha.SATURN)}
    for planet in TRANSIT_PLANETS:
        spans: tuple[SignSpan, ...] = transits.spans[planet]
        for i, span in enumerate(spans):
            if not lo <= span.start_jd < hi or i == 0:
                continue
            house = house_from(span.sign, transits.moon_sign)
            where = f"The {_ordinal(house)} sign from your Moon"
            if lagna_known:
                house_l = house_from(span.sign, facts.planet_table.lagna.rashi)
                where += f" and your {_ordinal(house_l)} house"
            where += f"; until {_day(span.end_jd, zone)}."
            # Rahu and Ketu always move backwards: only Saturn and Jupiter move back.
            back = span.retrograde_entry and planet in (Graha.SATURN, Graha.JUPITER)
            seen = (planet, span.sign) in explained
            explained.add((planet, span.sign))
            events.append(
                TimelineEvent(
                    date=_day(span.start_jd, zone),
                    title=f"{planet.value} {'moves back' if back else 'moves'} into "
                    f"{span.sign.english}{' (retrograde)' if back else ''}",
                    where=where,
                    text=(
                        f"The reading for {planet.value} in {span.sign.english} given above "
                        "applies again for this stay."
                        if seen
                        else transit_text(planet, house, texts)
                    ),
                    score=ashtakavarga_score(facts, planet, span.sign) if lagna_known else None,
                    kind="transit",
                    jd=span.start_jd,
                )
            )
            if planet in natal and span.sign is natal[planet] and not back:
                cycle = "twelve" if planet is Graha.JUPITER else "about thirty"
                events.append(
                    TimelineEvent(
                        date=_day(span.start_jd, zone),
                        title=f"{planet.value} return",
                        text=(
                            f"{planet.value} comes back to {span.sign.english}, the sign it "
                            f"occupied at your birth, completing its {cycle}-year round. "
                            "Tradition reads a return as the close of one chapter and the start "
                            f"of the next in the matters {planet.value} governs in your chart."
                        ),
                        kind="return",
                        jd=span.start_jd + 1e-6,
                    )
                )
    return events


_PHASE_TEXT = {
    Phase.RISING: "Saturn enters the 12th sign from your Moon: Sade Sati begins with its rising "
    "phase, traditionally felt in expenses, sleep and plans that take longer.",
    Phase.PEAK: "Saturn reaches your Moon sign: the peak of Sade Sati, a time to keep commitments "
    "realistic, rest well and build patiently.",
    Phase.SETTING: "Saturn moves to the 2nd sign from your Moon: the setting phase of Sade Sati, "
    "with care needed for money, family and speech as the pressure eases.",
}


def _saturn_events(facts: ChartFacts, zone: dt.tzinfo, lo: float, hi: float) -> list[TimelineEvent]:
    transits = facts.transits
    assert transits is not None
    events = []
    for period in transits.saturn_periods:
        shown: set[Phase] = set()
        for stay in period.phases:
            if stay.phase in shown or not lo <= stay.span.start_jd < hi:
                shown.add(stay.phase)
                continue
            shown.add(stay.phase)
            if period.kind is SaturnKind.SADE_SATI:
                title = f"Sade Sati: {stay.phase.value} phase"
                text = _PHASE_TEXT[stay.phase]
            else:
                title = f"{period.kind.value} begins"
                text = (
                    f"Saturn in the {_ordinal(stay.house_from_moon)} sign from your Moon, until "
                    f"{_day(period.end_jd, zone)}: a period of extra responsibility in the "
                    + (
                        "home and peace of mind."
                        if stay.house_from_moon == 4
                        else "matters of change and health; caution with risk is wise."
                    )
                )
            events.append(
                TimelineEvent(
                    date=_day(stay.span.start_jd, zone),
                    title=title,
                    text=text,
                    kind="saturn",
                    jd=stay.span.start_jd - 1e-6,
                )
            )
        if lo <= period.end_jd < hi and period.end_jd < transits.end_jd:
            events.append(
                TimelineEvent(
                    date=_day(period.end_jd, zone),
                    title=f"{period.kind.value} ends",
                    text="Saturn leaves the signs counted for it.",
                    kind="saturn",
                    jd=period.end_jd,
                )
            )
    return events


def _dasha_events(
    facts: ChartFacts, zone: dt.tzinfo, lo: float, hi: float, texts: Mapping[str, str] | None
) -> list[TimelineEvent]:
    return [
        TimelineEvent(
            date=_day(a.start_jd, zone),
            title=f"Dasha: {a.path[0].value}-{a.lord.value} begins, until {_day(a.end_jd, zone)}",
            where=placement(facts, a.lord, sub=True),
            text=antar_text(a.path[0], a.lord, texts).replace("\n", " "),
            kind="dasha",
            jd=a.start_jd,
        )
        for a in facts.vimshottari.antardashas
        if lo <= a.start_jd < hi
    ]


def _running(facts: ChartFacts, jd: float, lagna_known: bool) -> str:
    transits = facts.transits
    assert transits is not None
    parts = []
    if lagna_known:
        antar = next(
            (a for a in facts.vimshottari.antardashas if a.start_jd <= jd < a.end_jd), None
        )
        if antar is not None:
            parts.append(f"dasha {antar.path[0].value}-{antar.lord.value}")
    for planet in (Graha.SATURN, Graha.JUPITER, Graha.RAHU):
        parts.append(f"{planet.value} in {transits.sign_at(planet, jd).sign.english}")
    period = next((p for p in transits.saturn_periods if p.contains(jd)), None)
    if period is not None:
        parts.append(f"{period.kind.value} running")
    return "At the start of the year: " + "; ".join(parts) + "."


def build_timeline(
    facts: ChartFacts,
    zone: dt.tzinfo,
    now: dt.datetime,
    years: int,
    texts: Mapping[str, str] | None = None,
    *,
    lagna_known: bool = True,
) -> Timeline | None:
    transits = facts.transits
    if transits is None or years <= 0:
        return None
    start = julian_day_ut(now)
    out_years = []
    overview = []
    for n in range(years):
        lo, hi = start + n * YEAR, start + (n + 1) * YEAR
        events = _transit_events(facts, zone, lo, hi, texts, lagna_known)
        events += _saturn_events(facts, zone, lo, hi)
        if lagna_known:
            events += _dasha_events(facts, zone, lo, hi, texts)
        events.sort(key=lambda e: (e.jd, _ORDER[e.kind]))
        pratyantars = (
            Table(
                title="Shorter periods (pratyantar dashas)",
                header=("Period", "From", "To"),
                rows=tuple(
                    Row(
                        cells=(
                            "-".join(g.value for g in p.path),
                            _day(p.start_jd, zone),
                            _day(p.end_jd, zone),
                        )
                    )
                    for p in facts.vimshottari.pratyantardashas
                    if p.start_jd < hi and p.end_jd > lo
                ),
            )
            if lagna_known
            else None
        )
        label = f"{_day(lo, zone)} to {_day(hi, zone)}"
        out_years.append(
            TimelineYear(
                title=f"Year {n + 1}",
                dates=label,
                running=_running(facts, lo, lagna_known),
                events=tuple(events),
                pratyantars=pratyantars,
            )
        )
        antars = [
            f"{a.path[0].value}-{a.lord.value}"
            for a in facts.vimshottari.antardashas
            if a.start_jd < hi and a.end_jd > lo
        ]
        saturn = {
            p.kind.value for p in transits.saturn_periods if p.start_jd < hi and p.end_jd > lo
        }

        def signs(planet: Graha, lo: float = lo, hi: float = hi) -> str:
            stays = [
                s.sign.english for s in transits.spans[planet] if s.start_jd < hi and s.end_jd > lo
            ]
            return ", ".join(dict.fromkeys(stays))

        overview.append(
            Row(
                cells=(
                    f"{n + 1} ({utc_from_julian_day(lo).astimezone(zone).year}-"
                    f"{utc_from_julian_day(hi).astimezone(zone).year % 100:02d})",
                    *((", ".join(antars),) if lagna_known else ()),
                    signs(Graha.SATURN),
                    signs(Graha.JUPITER),
                    ", ".join(sorted(saturn)) or "—",
                ),
                highlight=bool(saturn),
            )
        )
    header = ("Year", *(("Dasha",) if lagna_known else ()), "Saturn", "Jupiter", "Saturn's periods")
    return Timeline(
        intro=timing_texts().timeline_intro.format(years=years),
        overview=Table(
            title=f"Your next {years} years at a glance", header=header, rows=tuple(overview)
        ),
        years=tuple(out_years),
    )
