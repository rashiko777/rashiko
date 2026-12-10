"""The daily rashiphal: for each Moon sign, the day read the way gochara is traditionally read,
from where the planets actually are.

The day's reading is the Moon's transit counted from the reader's Moon sign (``transit-moon-N``),
at sunrise over the catalogue's sky place (Ujjain, the traditional meridian of Indian
panchangs), with the time it moves on if it changes sign before the next sunrise. Chandrashtama
(the Moon in the 8th) is marked. Saturn, Jupiter, Rahu and Ketu give the longer background
(``transit-<planet>-N``, the same readings as the reports). All texts come from the active rule
release, so they are edited and reviewed in the Rule Studio.
"""

import datetime as dt
from collections.abc import Mapping
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import julian_day_ut, load_zone, utc_from_julian_day
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.nakshatra import nakshatra_position
from jyotish_engine.panchanga import tithi_of
from jyotish_engine.profile import CalculationProfile, SunriseDefinition
from jyotish_engine.transits import house_from
from jyotish_interpret.periods import TRANSIT_PLANETS, transit_text
from jyotish_server.orders.catalog import SkyPlace

_FROZEN = ConfigDict(frozen=True)

Tone = Literal["favourable", "mixed", "careful"]
TONE: Final[dict[int, Tone]] = {
    1: "favourable", 2: "mixed", 3: "favourable", 4: "careful", 5: "mixed", 6: "favourable",
    7: "favourable", 8: "careful", 9: "mixed", 10: "favourable", 11: "favourable", 12: "careful",
}  # fmt: skip
"""The Moon's gochara from the natal Moon (Phaladeepika): good in 1, 3, 6, 7, 10 and 11."""
HEADLINE: Final[dict[Tone, str]] = {
    "favourable": "A favourable day",
    "mixed": "A mixed day",
    "careful": "A day to go gently",
}
ORDINAL: Final = {1: "1st", 2: "2nd", 3: "3rd"}


def _ordinal(n: int) -> str:
    return ORDINAL.get(n, f"{n}th")


class Background(BaseModel):
    model_config = _FROZEN

    planet: str
    sign: str
    house: int
    text: str


class SignReading(BaseModel):
    model_config = _FROZEN

    slug: str
    """e.g. "aries" (the page's anchor)."""
    sign: str
    sanskrit: str
    moon_house: int
    tone: Tone
    headline: str
    chandrashtama: bool
    reading: str
    moon_moves: str | None
    """When the Moon changes sign before the next sunrise: when, and into which house."""
    background: tuple[Background, ...]


class DailyRashiphal(BaseModel):
    model_config = _FROZEN

    date: dt.date
    date_label: str
    place: str
    moon_sign: str
    """The Moon's sign at sunrise, e.g. "Sagittarius (Dhanu)"."""
    nakshatra: str
    tithi: str
    signs: tuple[SignReading, ...]


def _moon_change(
    ephemeris: Ephemeris, profile: CalculationProfile, start: float, end: float
) -> float | None:
    """When the Moon leaves its sign between ``start`` and ``end`` (to the minute), if it does."""

    def sign(jd: float) -> Rashi:
        return Rashi.of(ephemeris.positions(jd, profile)[Graha.MOON].longitude)

    if sign(end) == sign(start):
        return None
    lo, hi = start, end
    while hi - lo > 1 / 1440:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if sign(mid) == sign(start) else (lo, mid)
    return hi


def daily_rashiphal(
    day: dt.date,
    *,
    place: SkyPlace,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    texts: Mapping[str, str],
) -> DailyRashiphal:
    zone = load_zone(place.timezone)
    risen = profile.model_copy(update={"sunrise": SunriseDefinition.UPPER_LIMB_REFRACTION})
    midnight = julian_day_ut(dt.datetime.combine(day, dt.time(0), tzinfo=zone))
    sunrise = ephemeris.next_sunrise(midnight, place.latitude, place.longitude, risen)
    next_sunrise = ephemeris.next_sunrise(sunrise + 0.01, place.latitude, place.longitude, risen)
    at_sunrise = ephemeris.positions(sunrise, profile)
    moon = Rashi.of(at_sunrise[Graha.MOON].longitude)
    change = _moon_change(ephemeris, profile, sunrise, next_sunrise)
    noon = julian_day_ut(dt.datetime.combine(day, dt.time(12), tzinfo=zone))
    slow = ephemeris.positions(noon, profile)

    signs = []
    for reader in Rashi:
        house = house_from(moon, reader)
        tone = TONE[house]
        moves = None
        if change is not None:
            local = utc_from_julian_day(change).astimezone(zone)
            when = local.strftime("%H:%M") + ("" if local.date() == day else " (after midnight)")
            moves = (
                f"From {when} the Moon moves into your {_ordinal(house % 12 + 1)} sign; "
                "tomorrow's reading takes over."
            )
        signs.append(
            SignReading(
                slug=reader.english.lower(),
                sign=reader.english,
                sanskrit=reader.sanskrit,
                moon_house=house,
                tone=tone,
                headline="Chandrashtama: a day to go gently" if house == 8 else HEADLINE[tone],
                chandrashtama=house == 8,
                reading=transit_text(Graha.MOON, house, texts),
                moon_moves=moves,
                background=tuple(
                    Background(
                        planet=planet.value,
                        sign=Rashi.of(slow[planet].longitude).english,
                        house=house_from(Rashi.of(slow[planet].longitude), reader),
                        text=transit_text(
                            planet, house_from(Rashi.of(slow[planet].longitude), reader), texts
                        ),
                    )
                    for planet in TRANSIT_PLANETS
                ),
            )
        )
    sun, moon_lon = at_sunrise[Graha.SUN].longitude, at_sunrise[Graha.MOON].longitude
    return DailyRashiphal(
        date=day,
        date_label=f"{day.strftime('%A')}, {day.day} {day.strftime('%B')} {day.year}",
        place=place.label,
        moon_sign=f"{moon.english} ({moon.sanskrit})",
        nakshatra=nakshatra_position(moon_lon).nakshatra.english,
        tithi=tithi_of(sun, moon_lon).display,
        signs=tuple(signs),
    )
