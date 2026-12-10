"""What the Vedic and Western daily horoscopes share: the day's reference moment, the scoring of
an area from weighted factors, and the shape of the result (docs/specs/daily-horoscope.md,
sections 1 and 2).
The two systems' rules are in :mod:`.vedic` and :mod:`.western` and share nothing else."""

import datetime as dt
from collections.abc import Callable, Sequence
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import julian_day_ut, load_zone, utc_from_julian_day
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.profile import CalculationProfile, SunriseDefinition
from jyotish_server.orders.catalog import SkyPlace

_FROZEN = ConfigDict(frozen=True)

AreaKey = Literal["general", "career", "finance", "relationships", "health"]
AREAS: Final[tuple[AreaKey, ...]] = ("general", "career", "finance", "relationships", "health")
AREA_TITLE: Final[dict[AreaKey, str]] = {
    "general": "General outlook",
    "career": "Career",
    "finance": "Finance",
    "relationships": "Relationships",
    "health": "Health",
}

Tone = Literal["favourable", "mixed", "careful"]
HEADLINE: Final[dict[Tone, str]] = {
    "favourable": "A favourable day",
    "mixed": "A mixed day",
    "careful": "A day to go gently",
}
THRESHOLD: Final = 0.25


class Factor(BaseModel):
    """One weighted influence on an area: value +1, 0 or -1 (spec §2)."""

    model_config = _FROZEN

    name: str
    weight: int
    value: int
    why: str | None = None
    """The line shown when this factor is among the area's strongest."""
    noted: bool = False
    """Shown even at value 0 (an obstructed good transit)."""


def score(factors: Sequence[Factor]) -> float:
    total = sum(f.weight for f in factors)
    return sum(f.weight * f.value for f in factors) / total if total else 0.0


def tone_of(value: float) -> Tone:
    if value >= THRESHOLD:
        return "favourable"
    if value <= -THRESHOLD:
        return "careful"
    return "mixed"


def strongest(
    factors: Sequence[Factor], tone: "Tone", *, skip: str = "Moon", limit: int = 2
) -> tuple[str, ...]:
    """The "why" lines (spec §2): the factors with the largest weight x |value|, those agreeing
    with the area's tone first, listed order on ties, no phrase twice."""
    agrees = {"favourable": 1, "careful": -1, "mixed": 0}[tone]
    shown = [f for f in factors if f.name != skip and f.why and (f.value or f.noted)]
    ranked = sorted(
        shown,
        key=lambda f: (
            agrees != 0 and f.value != agrees,
            -f.weight * max(abs(f.value), 1 if f.noted else 0),
        ),
    )
    lines: list[str] = []
    phrases: set[str] = set()
    for f in ranked:
        phrase = (f.why or "").split(": ", 1)[-1]
        if f.why and phrase not in phrases:
            lines.append(f.why)
            phrases.add(phrase)
    return tuple(lines[:limit])


class Area(BaseModel):
    model_config = _FROZEN

    key: AreaKey
    title: str
    tone: Tone
    score: float
    text: str
    why: tuple[str, ...]


class PlanetRow(BaseModel):
    model_config = _FROZEN

    body: str
    sign: str
    house: int
    status: str
    """Vedic: favourable / obstructed (vedha) / unfavourable; Western: the aspect to the sign."""
    retrograde: bool


class Background(BaseModel):
    model_config = _FROZEN

    planet: str
    sign: str
    house: int
    text: str


class SignHoroscope(BaseModel):
    model_config = _FROZEN

    slug: str
    """e.g. "aries": the sign's page and anchor."""
    sign: str
    """English name, e.g. "Aries"."""
    name: str
    """The name shown first: Sanskrit for the Vedic rashi ("Mesha"), English for the Western."""
    dates: str | None = None
    """Western only: the usual date range of the Sun sign."""
    headline: str
    tone: Tone
    moon_house: int
    chandrashtama: bool = False
    areas: tuple[Area, ...]
    moon_moves: str | None
    planets: tuple[PlanetRow, ...]
    background: tuple[Background, ...] = ()


class DailyHoroscope(BaseModel):
    model_config = _FROZEN

    system: Literal["vedic", "western"]
    date: dt.date
    date_label: str
    reference: str
    """The moment the positions are taken, e.g. "Sunrise at Ujjain, 07:05 IST"."""
    sky: tuple[str, ...]
    """The day's sky in a few lines (Moon sign and nakshatra, tithi; lunar phase, aspects...)."""
    signs: tuple[SignHoroscope, ...]


ORDINAL: Final = {1: "1st", 2: "2nd", 3: "3rd"}


def ordinal(n: int) -> str:
    return ORDINAL.get(n, f"{n}th")


def date_label(day: dt.date) -> str:
    return f"{day.strftime('%A')}, {day.day} {day.strftime('%B')} {day.year}"


class Window(BaseModel):
    """The horoscope day: sunrise at the sky place to the next sunrise (spec §1)."""

    model_config = _FROZEN

    day: dt.date
    start: float
    end: float
    timezone: str

    @property
    def middle(self) -> float:
        """The Moon is read at the middle of the day: it changes sign at most once a day, so this
        is the sign it holds for the greater part of it (spec §1)."""
        return (self.start + self.end) / 2

    def local(self, jd: float) -> dt.datetime:
        return utc_from_julian_day(jd).astimezone(load_zone(self.timezone))

    def clock(self, jd: float) -> str:
        """ "HH:MM", with "(after midnight)" when it falls on the next date."""
        moment = self.local(jd)
        return moment.strftime("%H:%M") + ("" if moment.date() == self.day else " (after midnight)")


def day_window(
    day: dt.date, place: SkyPlace, ephemeris: Ephemeris, profile: CalculationProfile
) -> Window:
    risen = profile.model_copy(update={"sunrise": SunriseDefinition.UPPER_LIMB_REFRACTION})
    zone = load_zone(place.timezone)
    midnight = julian_day_ut(dt.datetime.combine(day, dt.time(0), tzinfo=zone))
    start = ephemeris.next_sunrise(midnight, place.latitude, place.longitude, risen)
    end = ephemeris.next_sunrise(start + 0.01, place.latitude, place.longitude, risen)
    return Window(day=day, start=start, end=end, timezone=place.timezone)


def sign_change(sign: Callable[[float], int], start: float, end: float) -> float | None:
    """When ``sign(jd)`` first changes between ``start`` and ``end``, to the minute (the Moon
    moves one sign in about 2¼ days, so it changes at most once in a day)."""
    first = sign(start)
    if sign(end) == first:
        return None
    lo, hi = start, end
    while hi - lo > 1 / 1440:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if sign(mid) == first else (lo, mid)
    return hi


def moon_moves(window: Window, change: float | None, house: int) -> str | None:
    """``house``: the Moon's house for the day (its sign at the middle of the day)."""
    if change is None:
        return None
    if change <= window.middle:
        before = (house - 2) % 12 + 1
        return (
            f"Until {window.clock(change)} the Moon is still in your {ordinal(before)} sign; "
            "this reading holds for the rest of the day."
        )
    return (
        f"From {window.clock(change)} the Moon moves into your {ordinal(house % 12 + 1)} sign; "
        "tomorrow's reading takes over."
    )
