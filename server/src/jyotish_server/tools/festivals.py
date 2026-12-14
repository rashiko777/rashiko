"""Hindu festivals for a year and a place, computed from the Sun and the Moon rather than copied
from a list.

How (as printed panchangs do it):

- Lunar months run from new moon to new moon (amanta). A month is named by the sign the Sun is in
  when it begins: the month beginning with the Sun in Pisces is Chaitra, in Aries Vaishakha, and
  so on. A month in which the Sun changes sign not at all is an extra (adhika) month; festivals
  are not held in it.
- A festival is a tithi of a month, kept on the day that tithi covers the time of day its worship
  belongs to: sunrise for most, midday (madhyahna) for Ram Navami and Ganesh Chaturthi, the
  afternoon (aparahna) for Dussehra, the evening (pradosh) for Diwali and Holika Dahan, midnight
  (nishita) for Shivaratri. When the tithi covers that time on two days, the day
  it covers more of is taken; when on neither, the day it begins.
- Makar Sankranti is solar: the day the Sun enters sidereal Capricorn (the next day when it does
  so after sunset).

Regional and sectarian traditions can keep some of these a day apart; the dates follow the most
widely used (Smarta, North Indian) reckoning.
"""

import datetime as dt
import itertools
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import julian_day_ut, load_zone, utc_from_julian_day
from jyotish_engine.domain import Graha
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.profile import CalculationProfile
from jyotish_server.tools.panchang import sun_times

_FROZEN = ConfigDict(frozen=True)

MONTHS: Final = (
    "Chaitra", "Vaishakha", "Jyeshtha", "Ashadha", "Shravana", "Bhadrapada",
    "Ashwin", "Kartika", "Margashirsha", "Pausha", "Magha", "Phalguna",
)  # fmt: skip

TITHI_NAMES: Final = (
    "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi", "Saptami",
    "Ashtami", "Navami", "Dashami", "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi",
)  # fmt: skip

Moment = Literal["sunrise", "morning", "madhyahna", "aparahna", "pradosh", "evening", "nishita"]


@dataclass(frozen=True)
class Rule:
    name: str
    month: int
    """Index in ``MONTHS`` (amanta: the dark half belongs to the month the new moon ends)."""
    tithi: int
    """1-15 bright half (15 = Purnima), 16-30 dark half (30 = Amavasya)."""
    moment: Moment
    about: str
    offset: int = 0
    """Days after the day found (Holi is the day after Holika Dahan)."""
    bhadra: Literal["night", "morning"] | None = None
    """Kept outside Bhadra (the first half of the Purnima). When no day has the time of day
    free of it: "night" keeps it that night once Bhadra ends, if before midnight, else the next
    day; "morning" keeps it the next morning if the Purnima lasts three muhurtas past sunrise."""


RULES: Final = (
    Rule("Vasant Panchami", 10, 5, "morning", "Saraswati puja, the coming of spring."),
    Rule("Maha Shivaratri", 10, 29, "nishita", "The great night of Shiva, kept awake in worship."),
    Rule(
        "Holika Dahan",
        11,
        15,
        "pradosh",
        "The bonfire on the full moon of Phalguna.",
        bhadra="night",
    ),
    Rule(
        "Holi",
        11,
        15,
        "pradosh",
        "The festival of colours, the day after Holika Dahan.",
        1,
        bhadra="night",
    ),
    Rule("Ugadi and Gudi Padwa", 0, 1, "sunrise", "The lunar new year; Chaitra Navratri begins."),
    Rule("Ram Navami", 0, 9, "madhyahna", "The birth of Rama, at midday."),
    Rule("Hanuman Jayanti", 0, 15, "sunrise", "The birth of Hanuman, on the full moon of Chaitra."),
    Rule("Akshaya Tritiya", 1, 3, "morning", "A day held good for every new beginning."),
    Rule("Guru Purnima", 3, 15, "sunrise", "The full moon that honours teachers."),
    Rule("Nag Panchami", 4, 5, "morning", "Worship of the serpent deities."),
    Rule(
        "Raksha Bandhan",
        4,
        15,
        "aparahna",
        "Sisters tie the rakhi on their brothers' wrists.",
        bhadra="morning",
    ),
    # Kept on the day Ashtami holds at sunrise; its worship is at the midnight that ends that day.
    Rule("Krishna Janmashtami", 4, 23, "sunrise", "The birth of Krishna, worshipped at midnight."),
    Rule("Ganesh Chaturthi", 5, 4, "madhyahna", "Ganesha's festival begins, for ten days."),
    Rule("Sharad Navratri begins", 6, 1, "sunrise", "Nine nights of the Goddess."),
    Rule("Dussehra (Vijayadashami)", 6, 10, "aparahna", "The victory of good over evil."),
    Rule("Karwa Chauth", 6, 19, "evening", "The married women's fast, broken at moonrise."),
    Rule("Dhanteras", 6, 28, "pradosh", "The first day of Diwali: Dhanvantari and new things."),
    Rule("Narak Chaturdashi", 6, 29, "sunrise", "Choti Diwali, the day before Lakshmi Puja."),
    Rule("Diwali (Lakshmi Puja)", 6, 30, "pradosh", "The festival of lights."),
    Rule("Govardhan Puja", 7, 1, "sunrise", "Krishna lifting Govardhan hill; Annakut."),
    Rule("Bhai Dooj", 7, 2, "aparahna", "Brothers visit their sisters."),
    Rule("Chhath Puja", 7, 6, "evening", "Evening offering to the setting Sun."),
)


class Festival(BaseModel):
    model_config = _FROZEN

    name: str
    date: dt.date
    date_label: str
    """e.g. "Sunday, 8 November"."""
    tithi: str
    """e.g. "Ashwin Amavasya" or "Chaitra Shukla Navami"."""
    about: str


class Festivals(BaseModel):
    model_config = _FROZEN

    place: str
    year: int
    festivals: tuple[Festival, ...]
    adhika: tuple[str, ...]
    """Extra months this year, e.g. "Adhika Jyeshtha (17 May to 15 Jun)"."""


def tithi_label(month: int, tithi: int) -> str:
    if tithi == 15:
        return f"{MONTHS[month]} Purnima"
    if tithi == 30:
        return f"{MONTHS[month]} Amavasya"
    half = "Shukla" if tithi < 15 else "Krishna"
    return f"{MONTHS[month]} {half} {TITHI_NAMES[(tithi - 1) % 15]}"


def _root(f: Callable[[float], float], lo: float, hi: float) -> float:
    """Where the increasing ``f`` crosses zero between ``lo`` and ``hi`` (to about a second)."""
    while hi - lo > 1e-5:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
    return (lo + hi) / 2


def _signed(angle: float) -> float:
    return (angle + 180) % 360 - 180


class LunarMonth(BaseModel):
    """An amanta lunar month: new moon to new moon."""

    model_config = _FROZEN

    start: float
    stop: float
    index: int
    """Index in ``MONTHS``."""
    adhika: bool
    """An extra month: the Sun changes sign not at all during it."""

    @property
    def name(self) -> str:
        return ("Adhika " if self.adhika else "") + MONTHS[self.index]


def lunar_months(
    start: float, end: float, ephemeris: Ephemeris, profile: CalculationProfile
) -> tuple[LunarMonth, ...]:
    """The lunar months whose new moons fall between ``start`` and ``end`` (Julian days)."""

    def lon(jd: float, graha: Graha) -> float:
        return ephemeris.position(jd, graha, profile).longitude

    def elongation(jd: float) -> float:
        return _signed(lon(jd, Graha.MOON) - lon(jd, Graha.SUN))

    new_moons: list[float] = []
    jd = start
    while jd < end:
        if elongation(jd) < 0 <= elongation(jd + 1):
            new_moons.append(_root(elongation, jd, jd + 1))
        jd += 1
    months = []
    for first, stop in itertools.pairwise(new_moons):
        sign = int(lon(first, Graha.SUN) // 30)
        months.append(
            LunarMonth(
                start=first,
                stop=stop,
                index=(sign + 1) % 12,
                adhika=int(lon(stop, Graha.SUN) // 30) == sign,
            )
        )
    return tuple(months)


def festivals(
    *,
    year: int,
    place: str,
    latitude: float,
    longitude: float,
    timezone: str,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
) -> Festivals:
    zone = load_zone(timezone)

    def lon(jd: float, graha: Graha) -> float:
        return ephemeris.position(jd, graha, profile).longitude

    def elongation(jd: float) -> float:
        return (lon(jd, Graha.MOON) - lon(jd, Graha.SUN)) % 360

    def local(jd: float) -> dt.date:
        return utc_from_julian_day(jd).astimezone(zone).date()

    # Lunar months from the November before the year to the February after it.
    months = lunar_months(
        julian_day_ut(dt.datetime(year - 1, 11, 1, tzinfo=dt.UTC)),
        julian_day_ut(dt.datetime(year + 1, 2, 1, tzinfo=dt.UTC)),
        ephemeris,
        profile,
    )

    @cache
    def day_parts(day: dt.date) -> dict[Moment, tuple[float, float]]:
        sunrise, sunset, next_sunrise = sun_times(
            latitude=latitude, longitude=longitude, zone=zone, day=day,
            ephemeris=ephemeris, profile=profile,
        )[:3]  # fmt: skip
        fifth, night = (sunset - sunrise) / 5, (next_sunrise - sunset) / 15
        return {
            "sunrise": (sunrise, sunrise + 1e-4),
            "morning": (sunrise, sunrise + 2 * fifth),
            "madhyahna": (sunrise + 2 * fifth, sunrise + 3 * fifth),
            "aparahna": (sunrise + 3 * fifth, sunrise + 4 * fifth),
            "pradosh": (sunset, sunset + 3 * night),
            "evening": (sunset, sunset + 5 * night),
            "nishita": (sunset + 7 * night, sunset + 8 * night),
        }

    def _crossing(start: float, stop: float, target: float) -> float:
        """When the elongation reaches ``target`` degrees in the month from ``start``."""

        def f(t: float) -> float:
            return (elongation(t) if t > start + 0.5 else 0.0) - target

        return _root(f, start, stop)

    found: list[Festival] = []
    adhika: list[str] = []
    for lunar in months:
        start, stop, month = lunar.start, lunar.stop, lunar.index
        if lunar.adhika:  # no sankranti: an extra month
            first, last = local(start), local(stop)
            if year in (first.year, last.year):
                adhika.append(
                    f"Adhika {MONTHS[month]} ({first.day} {first:%b} to {last.day} {last:%b})"
                )
            continue
        for rule in (r for r in RULES if r.month == month):
            t0 = start if rule.tithi == 1 else _crossing(start, stop, (rule.tithi - 1) * 12)
            t1 = stop if rule.tithi == 30 else _crossing(start, stop, rule.tithi * 12)
            # Bhadra (the Vishti karana) is the first half of the Purnima.
            free = _crossing(start, stop, 174.0) if rule.bhadra else t0
            overlaps: list[tuple[float, dt.date]] = []
            day = local(t0) - dt.timedelta(days=1)
            while day <= local(t1):
                a, b = day_parts(day)[rule.moment]
                covered = min(b, t1) - max(a, free)
                if covered > 0:
                    overlaps.append((covered, day))
                day += dt.timedelta(days=1)
            if overlaps:
                chosen = max(overlaps, key=lambda o: o[0])[1]
            elif rule.bhadra == "night":
                first = local(t0)
                after = free <= day_parts(first)["nishita"][1]
                chosen = first if after else first + dt.timedelta(days=1)
            elif rule.bhadra == "morning":
                last = local(t1)
                sunrise, noon = day_parts(last)["sunrise"][0], day_parts(last)["madhyahna"][0]
                lasts = t1 - sunrise >= 3 * (noon - sunrise) / 6  # 3 of the 15 day muhurtas
                chosen = last if lasts else local(free)
            else:
                chosen = local(t0)
            chosen += dt.timedelta(days=rule.offset)
            if chosen.year == year:
                found.append(
                    Festival(
                        name=rule.name,
                        date=chosen,
                        date_label=f"{chosen:%A}, {chosen.day} {chosen:%B}",
                        tithi=tithi_label(month, rule.tithi),
                        about=rule.about,
                    )
                )

    # Makar Sankranti: the Sun into sidereal Capricorn, in mid January.
    jan = julian_day_ut(dt.datetime(year, 1, 5, tzinfo=dt.UTC))
    entry = _root(lambda t: _signed(lon(t, Graha.SUN) - 270), jan, jan + 20)
    day = local(entry)
    if entry > day_parts(day)["pradosh"][0]:
        day += dt.timedelta(days=1)
    found.append(
        Festival(
            name="Makar Sankranti",
            date=day,
            date_label=f"{day:%A}, {day.day} {day:%B}",
            tithi="The Sun enters Capricorn",
            about="The Sun turns north; kites, til and gur.",
        )
    )
    return Festivals(
        place=place,
        year=year,
        festivals=tuple(sorted(found, key=lambda f: f.date)),
        adhika=tuple(adhika),
    )
