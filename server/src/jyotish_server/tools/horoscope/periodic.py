"""Weekly, monthly and yearly Vedic Moon sign horoscopes (docs/specs/periodic-horoscope.md).

Every day of the period is read as the daily horoscope reads it (``read_sign``); the period's tone
compares the mean of those days with the usual period of the same length (spec §3), and the lines
shown are the reviewed texts of ``vedic.yaml`` and the Rule Studio's ``transit-*`` readings.
"""

import datetime as dt
import itertools
from collections import Counter
from collections.abc import Mapping, Sequence
from statistics import mean
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.ephemeris import BodyPosition, Ephemeris
from jyotish_engine.profile import CalculationProfile
from jyotish_engine.transits import house_from
from jyotish_interpret.periods import TRANSIT_PLANETS, transit_text
from jyotish_server.orders.catalog import SkyPlace
from jyotish_server.tools.horoscope.common import (
    AREA_TITLE,
    AREAS,
    AreaKey,
    Factor,
    PlanetRow,
    Tone,
    day_window,
    ordinal,
    strongest,
)
from jyotish_server.tools.horoscope.vedic import WEIGHTS, read_sign, vedic_texts

_FROZEN = ConfigDict(frozen=True)

PeriodKind = Literal["weekly", "monthly", "yearly"]
NOUN: Final[dict[PeriodKind, str]] = {"weekly": "week", "monthly": "month", "yearly": "year"}

# Spec §3: the long-run mean of the daily score (every day and sign, 2000-2059) and the spread
# of the period means around it; scripts/calibrate_periods.py recomputes them.
MU: Final[dict[AreaKey, float]] = {
    "general": -0.2989,
    "career": -0.3810,
    "finance": -0.0862,
    "relationships": -0.0590,
    "health": -0.4126,
}
SIGMA: Final[dict[PeriodKind, dict[AreaKey, float]]] = {
    "weekly": {"general": 0.2876, "career": 0.3443, "finance": 0.3491,
               "relationships": 0.3782, "health": 0.3362},
    "monthly": {"general": 0.2187, "career": 0.2806, "finance": 0.3048,
                "relationships": 0.3257, "health": 0.2787},
    "yearly": {"general": 0.1362, "career": 0.1654, "finance": 0.1508,
               "relationships": 0.1082, "health": 0.1291},
}  # fmt: skip
Z_THRESHOLD: Final = 0.5

FAST_MOVERS: Final = (Graha.SUN, Graha.MARS, Graha.MERCURY, Graha.VENUS)
YEAR_PLANETS: Final = (Graha.JUPITER, Graha.SATURN)
SLOW_MOVERS: Final = (Graha.JUPITER, Graha.SATURN, Graha.RAHU)
STATIONS: Final = (Graha.MERCURY, Graha.VENUS, Graha.MARS, Graha.JUPITER, Graha.SATURN)
SATURN_PHASE: Final[dict[int, str]] = {
    12: "Sade Sati, rising phase",
    1: "Sade Sati, peak phase",
    2: "Sade Sati, setting phase",
    4: "Kantaka Shani (dhaiya)",
    8: "Ashtama Shani (dhaiya)",
}


class PeriodArea(BaseModel):
    model_config = _FROZEN

    key: AreaKey
    title: str
    tone: Tone
    score: float
    """z: how far the period is from the usual one, in spreads (spec §3)."""
    why: tuple[str, ...]


class PeriodDay(BaseModel):
    model_config = _FROZEN

    date: dt.date
    label: str
    """e.g. "Mon 14"."""
    tone: Tone
    """The day's general outlook, as on the daily page."""
    chandrashtama: bool


class PeriodMonth(BaseModel):
    model_config = _FROZEN

    month: int
    label: str
    tone: Tone


class Movement(BaseModel):
    model_config = _FROZEN

    date: dt.date
    label: str
    text: str


class SlowStay(BaseModel):
    """A slow planet's stay in one sign within the year, with its reading."""

    model_config = _FROZEN

    planet: str
    sign: str
    house: int
    start: str
    end: str
    text: str


class PeriodSign(BaseModel):
    model_config = _FROZEN

    slug: str
    sign: str
    name: str
    headline: str
    tone: Tone
    intro: tuple[str, ...]
    areas: tuple[PeriodArea, ...]
    days: tuple[PeriodDay, ...] = ()
    """Week and month: each day with its tone."""
    months: tuple[PeriodMonth, ...] = ()
    """Year: each month with its tone."""
    movements: tuple[Movement, ...]
    slow: tuple[SlowStay, ...] = ()
    """Year: Jupiter, Saturn, Rahu and Ketu, each stay in a sign."""
    saturn: tuple[str, ...] = ()
    """Year: Saturn's phases from the sign (Sade Sati, dhaiya)."""


class PeriodHoroscope(BaseModel):
    model_config = _FROZEN

    system: Literal["vedic"] = "vedic"
    kind: PeriodKind
    start: dt.date
    end: dt.date
    label: str
    """e.g. "14 to 20 December 2026", "December 2026", "2027"."""
    reference: str
    signs: tuple[PeriodSign, ...]


# ----------------------------------------------------------------- the period


def period_span(kind: PeriodKind, today: dt.date, offset: int = 0) -> tuple[dt.date, dt.date]:
    """The period containing ``today`` (``offset`` 1: the one after). From 1 December the year
    is the coming one (spec §1)."""
    if kind == "weekly":
        start = today - dt.timedelta(days=today.weekday()) + dt.timedelta(weeks=offset)
        return start, start + dt.timedelta(days=6)
    if kind == "monthly":
        index = today.year * 12 + today.month - 1 + offset
        start = dt.date(index // 12, index % 12 + 1, 1)
        following = dt.date((index + 1) // 12, (index + 1) % 12 + 1, 1)
        return start, following - dt.timedelta(days=1)
    year = today.year + (1 if today.month == 12 else 0) + offset
    return dt.date(year, 1, 1), dt.date(year, 12, 31)


def day_month(day: dt.date) -> str:
    return f"{day.day} {day.strftime('%B')}"


def period_label(kind: PeriodKind, start: dt.date, end: dt.date) -> str:
    if kind == "yearly":
        return str(start.year)
    if kind == "monthly":
        return f"{start.strftime('%B')} {start.year}"
    if start.year != end.year:
        return f"{day_month(start)} {start.year} to {day_month(end)} {end.year}"
    if start.month != end.month:
        return f"{day_month(start)} to {day_month(end)} {end.year}"
    return f"{start.day} to {day_month(end)} {end.year}"


def period_tone(kind: PeriodKind, area: AreaKey, mean_score: float) -> tuple[Tone, float]:
    z = (mean_score - MU[area]) / SIGMA[kind][area]
    tone: Tone = "favourable" if z >= Z_THRESHOLD else "careful" if z <= -Z_THRESHOLD else "mixed"
    return tone, z


def headline(kind: PeriodKind, tone: Tone) -> str:
    noun = NOUN[kind]
    return {
        "favourable": f"A favourable {noun}",
        "mixed": f"A mixed {noun}",
        "careful": f"A {noun} to go gently",
    }[tone]


def _runs(days: Sequence[dt.date]) -> list[tuple[dt.date, dt.date]]:
    """Consecutive dates grouped into (first, last) runs."""
    runs: list[tuple[dt.date, dt.date]] = []
    for day in days:
        if runs and day - runs[-1][1] == dt.timedelta(days=1):
            runs[-1] = (runs[-1][0], day)
        else:
            runs.append((day, day))
    return runs


def _and(items: Sequence[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _when(days: Sequence[dt.date], kind: PeriodKind) -> str:
    """Days as words: "Tuesday 15 and Wednesday 16" in a week, "3 to 5 December" in a month."""
    if kind == "weekly":
        return _and([f"{d.strftime('%A')} {d.day}" for d in days])
    parts = []
    for first, last in _runs(days):
        if first == last:
            parts.append(day_month(first))
        elif first.month == last.month:
            parts.append(f"{first.day} to {day_month(last)}")
        else:
            parts.append(f"{day_month(first)} to {day_month(last)}")
    return _and(parts)


# ----------------------------------------------------------------- the sky, day by day


class SkyDay(BaseModel):
    model_config = _FROZEN

    date: dt.date
    positions: dict[Graha, BodyPosition]
    """At sunrise over the sky place; the Moon at the middle of the day (daily spec §1)."""


def sky_days(
    start: dt.date,
    end: dt.date,
    *,
    place: SkyPlace,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
) -> tuple[SkyDay, ...]:
    days = []
    day = start
    while day <= end:
        window = day_window(day, place, ephemeris, profile)
        positions = {
            **ephemeris.positions(window.start, profile),
            Graha.MOON: ephemeris.position(window.middle, Graha.MOON, profile),
        }
        days.append(SkyDay(date=day, positions=positions))
        day += dt.timedelta(days=1)
    return tuple(days)


class _Event(BaseModel):
    model_config = _FROZEN

    date: dt.date
    planet: Graha
    kind: Literal["ingress", "retrograde", "direct"]
    sign: Rashi


def _events(
    days: Sequence[SkyDay], planets: Sequence[Graha], stations: Sequence[Graha]
) -> list[_Event]:
    """Sign changes and stations between consecutive sunrises, dated to the second day (§5.4).
    ``days`` starts on the eve of the period, so a change on its first day is listed."""
    events = []
    for before, after in itertools.pairwise(days):
        for planet in planets:
            sign = Rashi.of(after.positions[planet].longitude)
            if sign != Rashi.of(before.positions[planet].longitude):
                events.append(_Event(date=after.date, planet=planet, kind="ingress", sign=sign))
        for planet in stations:
            was, now = before.positions[planet].retrograde, after.positions[planet].retrograde
            if was != now:
                events.append(
                    _Event(
                        date=after.date,
                        planet=planet,
                        kind="retrograde" if now else "direct",
                        sign=Rashi.of(after.positions[planet].longitude),
                    )
                )
    return events


def _movement(event: _Event, reader: Rashi) -> Movement:
    house = house_from(event.sign, reader)
    planet = event.planet
    line = vedic_texts().planets[planet][house]
    line = line[0].upper() + line[1:]
    if event.kind != "ingress":
        text = (
            f"{planet.value} turns {event.kind} in your {ordinal(house)} sign "
            f"({event.sign.english})."
        )
    elif planet is Graha.RAHU:
        ketu = (house + 5) % 12 + 1
        text = (
            f"Rahu and Ketu move into your {ordinal(house)} and {ordinal(ketu)} signs "
            f"({event.sign.english} and {Rashi((int(event.sign) + 6) % 12).english}). {line}"
        )
    else:
        text = (
            f"{planet.value} moves into your {ordinal(house)} sign ({event.sign.english}). {line}"
        )
    return Movement(date=event.date, label=day_month(event.date), text=text)


# ----------------------------------------------------------------- one sign


def _value(row: PlanetRow) -> int:
    return 1 if row.status == "favourable" else 0 if row.status.startswith("obstructed") else -1


def _stays(houses: Sequence[int], dates: Sequence[dt.date]) -> list[tuple[int, dt.date, dt.date]]:
    """Consecutive days in one house, as (house, first, last)."""
    runs: list[tuple[int, dt.date, dt.date]] = []
    for house, day in zip(houses, dates, strict=True):
        if runs and runs[-1][0] == house:
            runs[-1] = (house, runs[-1][1], day)
        else:
            runs.append((house, day, day))
    return runs


def _span(first: dt.date, last: dt.date, start: dt.date, end: dt.date) -> str:
    if first == start and last == end:
        return "all year"
    if first == start:
        return f"to {day_month(last)}"
    if last == end:
        return f"from {day_month(first)}"
    return f"{day_month(first)} to {day_month(last)}"


def _year_why(
    key: AreaKey, tone: Tone, rows: Sequence[Mapping[str, PlanetRow]], dates: Sequence[dt.date]
) -> tuple[str, ...]:
    """Spec §4, a year: each house Jupiter and Saturn hold for a month or more, with its dates,
    those agreeing with the area's tone first, then the longest."""
    lines: list[tuple[bool, int, str]] = []
    agrees = {"favourable": 1, "careful": -1, "mixed": 0}[tone]
    for planet in YEAR_PLANETS:
        if planet not in WEIGHTS[key]:
            continue
        daily = [r[planet.value] for r in rows]
        runs = _stays([r.house for r in daily], dates)
        for house in dict.fromkeys(h for h, _, _ in runs):
            held = [(f, la) for h, f, la in runs if h == house]
            days = sum((la - f).days + 1 for f, la in held)
            if days < 30:
                continue
            value = _value(next(r for r in daily if r.house == house))
            when = ", ".join(_span(f, la, dates[0], dates[-1]) for f, la in held)
            line = f"{planet.value} in your {ordinal(house)} ({when}): "
            lines.append(
                (
                    agrees != 0 and value != agrees,
                    -days,
                    line + vedic_texts().planets[planet][house],
                )
            )
    return tuple(line for _, _, line in sorted(lines))[:3]


def _why_lines(
    kind: PeriodKind,
    key: AreaKey,
    tone: Tone,
    rows: Sequence[Mapping[str, PlanetRow]],
    dates: Sequence[dt.date],
) -> tuple[str, ...]:
    """Spec §4: each planet weighed over the period, its line for the house it holds longest."""
    if kind == "yearly":
        return _year_why(key, tone, rows, dates)
    factors = []
    for planet, weight in WEIGHTS[key].items():
        if planet is Graha.MOON:
            continue
        daily = [r[planet.value] for r in rows]
        average = mean(_value(r) for r in daily)
        value = 1 if average >= 1 / 3 else -1 if average <= -1 / 3 else 0
        houses = [r.house for r in daily]
        main = Counter(houses).most_common(1)[0][0]
        # the other houses it holds in the period, e.g. "your 8th until 16 December"
        moves = ", ".join(
            f"your {ordinal(h)} "
            + (f"until {day_month(last)}" if i == 0 else f"from {day_month(first)}")
            for i, (h, first, last) in enumerate(_stays(houses, dates))
            if h != main
        )
        where = f"{planet.value} in your {ordinal(main)}" + (f" ({moves})" if moves else "")
        factors.append(
            Factor(
                name=planet.value,
                weight=weight,
                value=value,
                why=f"{where}: {vedic_texts().planets[planet][main]}",
            )
        )
    return strongest(factors, tone, limit=3)


def _slow_stays(
    days: Sequence[SkyDay], reader: Rashi, texts: Mapping[str, str]
) -> tuple[SlowStay, ...]:
    stays = []
    for planet in TRANSIT_PLANETS:
        runs: list[tuple[Rashi, dt.date, dt.date]] = []
        for day in days:
            sign = Rashi.of(day.positions[planet].longitude)
            if runs and runs[-1][0] == sign:
                runs[-1] = (sign, runs[-1][1], day.date)
            else:
                runs.append((sign, day.date, day.date))
        for sign, first, last in runs:
            house = house_from(sign, reader)
            stays.append(
                SlowStay(
                    planet=planet.value,
                    sign=sign.english,
                    house=house,
                    start=day_month(first),
                    end=day_month(last),
                    text=transit_text(planet, house, texts),
                )
            )
    return tuple(stays)


def _saturn_phases(stays: Sequence[SlowStay]) -> tuple[str, ...]:
    saturn = [s for s in stays if s.planet == Graha.SATURN.value]
    lines = [
        f"{s.start} to {s.end}: {SATURN_PHASE[s.house]} (Saturn in your {ordinal(s.house)})."
        for s in saturn
        if s.house in SATURN_PHASE
    ]
    return tuple(lines) if lines else ("No Sade Sati or dhaiya this year.",)


def read_period(
    kind: PeriodKind,
    reader: Rashi,
    days: Sequence[SkyDay],
    events: Sequence[_Event],
    texts: Mapping[str, str],
) -> PeriodSign:
    dates = [d.date for d in days]
    daily = [read_sign(reader, d.positions, texts) for d in days]
    rows = [{row.body: row for row in planets} for _, planets, _ in daily]
    areas = []
    for index, key in enumerate(AREAS):
        tone, z = period_tone(kind, key, mean(day[0][index].score for day in daily))
        areas.append(
            PeriodArea(
                key=key,
                title=AREA_TITLE[key],
                tone=tone,
                score=round(z, 2),
                why=_why_lines(kind, key, tone, rows, dates),
            )
        )
    general = areas[0].tone
    day_rows = tuple(
        PeriodDay(
            date=d,
            label=f"{d.strftime('%a')} {d.day}",
            tone=day[0][0].tone,
            chandrashtama=day[2] == 8,
        )
        for d, day in zip(dates, daily, strict=True)
    )
    intro: list[str] = []
    if kind == "weekly":
        houses = list(dict.fromkeys(day[2] for day in daily))
        intro.append(
            f"This week the Moon moves through your {_and([ordinal(h) for h in houses])} signs."
        )
    if kind == "monthly":
        sun = [(r["Sun"].house, d) for r, d in zip(rows, dates, strict=True)]
        runs: list[tuple[int, dt.date, dt.date]] = []
        for house, d in sun:
            if runs and runs[-1][0] == house:
                runs[-1] = (house, runs[-1][1], d)
            else:
                runs.append((house, d, d))
        for i, (house, first, last) in enumerate(runs):
            span = (
                "All month"
                if len(runs) == 1
                else f"Until {day_month(last)}"
                if i == 0
                else f"From {day_month(first)}"
            )
            intro.append(
                f"{span}, the Sun is in your {ordinal(house)} sign: "
                f"{vedic_texts().planets[Graha.SUN][house]}"
            )
    if kind != "yearly":
        gentle = [d.date for d in day_rows if d.chandrashtama]
        if gentle:
            intro.append(
                f"Chandrashtama (the Moon in your 8th) on {_when(gentle, kind)}: "
                f"{'days' if len(gentle) > 1 else 'a day'} to go gently."
            )
        good = [d.date for d in day_rows if d.tone == "favourable"]
        if good:
            intro.append(f"The best days: {_when(good, kind)}.")
    months: tuple[PeriodMonth, ...] = ()
    slow: tuple[SlowStay, ...] = ()
    saturn: tuple[str, ...] = ()
    if kind == "yearly":
        by_month: dict[int, list[float]] = {}
        for d, day in zip(dates, daily, strict=True):
            by_month.setdefault(d.month, []).append(day[0][0].score)
        months = tuple(
            PeriodMonth(
                month=m,
                label=dt.date(2000, m, 1).strftime("%B"),
                tone=period_tone("monthly", "general", mean(scores))[0],
            )
            for m, scores in sorted(by_month.items())
        )
        slow = _slow_stays(days, reader, texts)
        saturn = _saturn_phases(slow)
    return PeriodSign(
        slug=reader.english.lower(),
        sign=reader.english,
        name=reader.sanskrit,
        headline=headline(kind, general),
        tone=general,
        intro=tuple(intro),
        areas=tuple(areas),
        days=day_rows if kind != "yearly" else (),
        months=months,
        movements=tuple(_movement(e, reader) for e in events),
        slow=slow,
        saturn=saturn,
    )


def periodic_horoscope(
    kind: PeriodKind,
    start: dt.date,
    end: dt.date,
    *,
    place: SkyPlace,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    texts: Mapping[str, str],
) -> PeriodHoroscope:
    eve = start - dt.timedelta(days=1)
    with_eve = sky_days(eve, end, place=place, ephemeris=ephemeris, profile=profile)
    events = (
        _events(with_eve, SLOW_MOVERS, YEAR_PLANETS)
        if kind == "yearly"
        else _events(with_eve, (*FAST_MOVERS, *SLOW_MOVERS), STATIONS)
    )
    days = with_eve[1:]
    return PeriodHoroscope(
        kind=kind,
        start=start,
        end=end,
        label=period_label(kind, start, end),
        reference=f"Each day read at sunrise over {place.label}; the tone compares the "
        f"{NOUN[kind]} with the usual {NOUN[kind]} for the sign.",
        signs=tuple(read_period(kind, reader, days, events, texts) for reader in Rashi),
    )
