"""Month by month: the next twelve calendar months, with the Sun, Mars, Mercury and Venus read
from the Moon sign (gochara) and the dasha and slow planets running (texts in ``months.yaml``).

Needs the fast planets' transits (``build_chart_facts(..., as_of=..., with_transits=True)``).
"""

import datetime as dt
from functools import cache
from itertools import pairwise
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import julian_day_ut, utc_from_julian_day
from jyotish_engine.domain import Graha
from jyotish_engine.facts import ChartFacts
from jyotish_engine.transits import FAST_GRAHAS, SignSpan, house_from
from jyotish_server.reports import format as fmt

_FROZEN = ConfigDict(frozen=True, extra="forbid")


class Tone(BaseModel):
    model_config = _FROZEN

    good: str
    mixed: str
    care: str


class MonthTexts(BaseModel):
    model_config = _FROZEN

    intro: str
    good: dict[Graha, tuple[int, ...]]
    Sun: dict[int, str]
    Mars: dict[int, str]
    Mercury: dict[int, str]
    Venus: dict[int, str]
    tone: Tone

    def reading(self, g: Graha, house: int) -> str:
        texts: dict[int, str] = getattr(self, g.value)
        return texts[house]


@cache
def month_texts() -> MonthTexts:
    path = Path(__file__).parent / "months.yaml"
    texts = MonthTexts.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    for g in FAST_GRAHAS:
        if set(getattr(texts, g.value)) != set(range(1, 13)):
            raise ValueError(f"months.yaml needs every house for {g.value}")
    if set(texts.good) != set(FAST_GRAHAS):
        raise ValueError("months.yaml needs the favourable houses of each fast planet")
    return texts


class MonthReading(BaseModel):
    model_config = _FROZEN

    heading: str
    dates: str
    text: str
    favourable: bool


class Month(BaseModel):
    model_config = _FROZEN

    title: str
    tone: str
    running: str
    readings: tuple[MonthReading, ...]


class Months(BaseModel):
    model_config = _FROZEN

    intro: str
    months: tuple[Month, ...]


def _ordinal(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def _the(g: Graha) -> str:
    return f"The {g.value}" if g is Graha.SUN else g.value


def _month_starts(now: dt.datetime, zone: dt.tzinfo, count: int) -> list[dt.datetime]:
    local = now.astimezone(zone)
    starts = []
    year, month = local.year, local.month
    for _ in range(count + 1):
        starts.append(dt.datetime(year, month, 1, tzinfo=zone))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return starts


def _day(jd: float, zone: dt.tzinfo) -> str:
    return fmt.date(utc_from_julian_day(jd).astimezone(zone).date())


def _running(facts: ChartFacts, jd: float, lagna_known: bool) -> str:
    transits = facts.transits
    assert transits is not None
    parts = []
    if lagna_known:
        level = next((p for p in facts.vimshottari.pratyantardashas if p.start_jd <= jd < p.end_jd),
                     None)  # fmt: skip
        if level is not None:
            parts.append("dasha " + "-".join(g.value for g in level.path))
    for planet in (Graha.JUPITER, Graha.SATURN, Graha.RAHU):
        parts.append(f"{planet.value} in {transits.sign_at(planet, jd).sign.english}")
    return "In the middle of the month: " + "; ".join(parts) + "."


def build_months(
    facts: ChartFacts, zone: dt.tzinfo, now: dt.datetime, count: int, *, lagna_known: bool = True
) -> Months | None:
    transits = facts.transits
    if count <= 0 or transits is None or not transits.fast:
        return None
    texts = month_texts()
    moon = transits.moon_sign
    starts = _month_starts(now, zone, count)
    months = []
    for begin, end in pairwise(starts):
        lo, hi = julian_day_ut(begin), julian_day_ut(end)
        lo = max(lo, transits.fast[Graha.SUN][0].start_jd)  # the month running now: from today
        readings = []
        for g in FAST_GRAHAS:
            spans: list[SignSpan] = [
                s for s in transits.fast[g] if s.start_jd < hi and s.end_jd > lo
            ]
            for span in spans:
                house = house_from(span.sign, moon)
                when = (
                    "all month"
                    if span.start_jd <= lo and span.end_jd >= hi
                    else f"from {_day(span.start_jd, zone)}"
                    if span.start_jd > lo
                    else f"until {_day(span.end_jd, zone)}"
                )
                readings.append(
                    MonthReading(
                        heading=f"{_the(g)} in {span.sign.english}, "
                        f"{_ordinal(house)} from your Moon",
                        dates=when,
                        text=texts.reading(g, house),
                        favourable=house in texts.good[g],
                    )
                )
        # The tone weighs each planet by how much of the month it spends in each house.
        score = 0.0
        for g in FAST_GRAHAS:
            for span in transits.fast[g]:
                share = max(0.0, min(span.end_jd, hi) - max(span.start_jd, lo)) / (hi - lo)
                score += share if house_from(span.sign, moon) in texts.good[g] else -share
        tone = (
            texts.tone.good if score >= 1 else texts.tone.care if score <= -1 else texts.tone.mixed
        )
        months.append(
            Month(
                title=f"{begin:%B %Y}",
                tone=tone,
                running=_running(facts, (lo + hi) / 2, lagna_known),
                readings=tuple(readings),
            )
        )
    return Months(intro=" ".join(texts.intro.split()), months=tuple(months))
