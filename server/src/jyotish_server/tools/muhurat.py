"""Muhurat: the day's good and bad times for a place: Choghadiya (eight parts of the day and
eight of the night), the planetary horas, Brahma muhurta, Abhijit, and the periods to avoid
(Rahu Kaal, Yamaganda, Gulika). Every period is a fixed share of the time between sunrise and
sunset (or sunset and the next sunrise), so it is as exact as those two moments.

Rules: Choghadiya and hora as printed panchangs give them (the day's first Choghadiya and hora
belong to the weekday's lord; horas then follow the Chaldean order Sun, Venus, Mercury, Moon,
Saturn, Jupiter, Mars; the night's Choghadiya steps back two in that order). Brahma muhurta is
the second-last of the night's fifteen muhurtas before sunrise.
"""

import datetime as dt
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import load_zone
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.panchanga import Vara
from jyotish_engine.profile import CalculationProfile
from jyotish_server.tools.panchang import (
    GULIKA,
    RAHU_KAAL,
    YAMAGANDA,
    Period,
    labeller,
    sun_times,
)

_FROZEN = ConfigDict(frozen=True)

Quality = Literal["good", "neutral", "bad"]

CHALDEAN: Final = ("Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars")
"""The hora order; also the order of the Choghadiya names, one per planet."""

CHOGHADIYA: Final[dict[str, tuple[str, Quality, str]]] = {
    "Sun": ("Udveg", "bad", "anxiety; suits government work only"),
    "Venus": ("Char", "neutral", "movement; good for travel"),
    "Mercury": ("Labh", "good", "gain; good for business and learning"),
    "Moon": ("Amrit", "good", "nectar; good for every kind of work"),
    "Saturn": ("Kaal", "bad", "loss; avoid new beginnings"),
    "Jupiter": ("Shubh", "good", "auspicious; good for ceremonies and marriage"),
    "Mars": ("Rog", "bad", "illness; avoid new beginnings"),
}
"""The Choghadiya ruled by each planet: its name, its nature and what it suits."""

WEEKDAY_LORD: Final = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
"""Sunday first, as ``Vara``."""

HORA_SUITS: Final[dict[str, str]] = {
    "Sun": "authority, government and health",
    "Venus": "love, art, comfort and buying beautiful things",
    "Mercury": "study, writing, trade and communication",
    "Moon": "travel, the public and caring for others",
    "Saturn": "hard work and long tasks; less good for beginnings",
    "Jupiter": "learning, ceremonies, money and good advice",
    "Mars": "courage, sport, property and disputes; less good for gentle work",
}


class Slot(BaseModel):
    model_config = _FROZEN

    name: str
    planet: str
    quality: Quality
    suits: str
    start: str
    end: str
    night: bool


class Muhurat(BaseModel):
    model_config = _FROZEN

    place: str
    date: dt.date
    date_label: str
    timezone: str
    vara: str
    sunrise: str
    sunset: str
    brahma_muhurta: Period
    abhijit: Period
    rahu_kaal: Period
    yamaganda: Period
    gulika: Period
    choghadiya: tuple[Slot, ...]
    """Eight from sunrise to sunset, then eight from sunset to the next sunrise."""
    horas: tuple[Slot, ...]
    """Twelve from sunrise to sunset, then twelve to the next sunrise."""


def choghadiya_lords(weekday: int, *, night: bool) -> tuple[str, ...]:
    """The eight Choghadiya lords of a day (``weekday``: 0 = Sunday) or its night."""
    first = CHALDEAN.index(WEEKDAY_LORD[weekday])
    if night:  # the night begins five places on and steps back two each time
        start = (first + 5) % 7
        return tuple(CHALDEAN[(start - 2 * i) % 7] for i in range(8))
    return tuple(CHALDEAN[(first + i) % 7] for i in range(8))


def hora_lords(weekday: int) -> tuple[str, ...]:
    """The 24 hora lords from sunrise (``weekday``: 0 = Sunday)."""
    first = CHALDEAN.index(WEEKDAY_LORD[weekday])
    return tuple(CHALDEAN[(first + i) % 7] for i in range(24))


def muhurat(
    *,
    place: str,
    latitude: float,
    longitude: float,
    timezone: str,
    day: dt.date,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
) -> Muhurat:
    zone = load_zone(timezone)
    sunrise, sunset, next_sunrise, last_sunset = sun_times(
        latitude=latitude, longitude=longitude, zone=zone, day=day,
        ephemeris=ephemeris, profile=profile, previous_sunset=True,
    )  # fmt: skip
    label = labeller(zone, day)
    vara = Vara((day.weekday() + 1) % 7)
    weekday = int(vara)
    day_part, night_part = (sunset - sunrise) / 8, (next_sunrise - sunset) / 8

    def slots(
        lords: tuple[str, ...], start: float, part: float, *, night: bool, hora: bool
    ) -> list[Slot]:
        out = []
        for i, lord in enumerate(lords):
            name, quality, suits = CHOGHADIYA[lord]
            out.append(
                Slot(
                    name=f"{lord} hora" if hora else name,
                    planet=lord,
                    quality=quality,
                    suits=HORA_SUITS[lord] if hora else suits,
                    start=label(start + i * part),
                    end=label(start + (i + 1) * part),
                    night=night,
                )
            )
        return out

    days = slots(choghadiya_lords(weekday, night=False), sunrise, day_part, night=False, hora=False)
    night_lords = choghadiya_lords(weekday, night=True)
    nights = slots(night_lords, sunset, night_part, night=True, hora=False)
    choghadiya = days + nights
    lords = hora_lords(weekday)
    horas = slots(lords[:12], sunrise, (sunset - sunrise) / 12, night=False, hora=True) + slots(
        lords[12:], sunset, (next_sunrise - sunset) / 12, night=True, hora=True
    )
    night_muhurta = (sunrise - last_sunset) / 15
    day_muhurta = (sunset - sunrise) / 15

    def eighth(n: int) -> Period:
        return Period(start=label(sunrise + (n - 1) * day_part), end=label(sunrise + n * day_part))

    return Muhurat(
        place=place,
        date=day,
        date_label=f"{day.strftime('%A')}, {day.day} {day.strftime('%B')} {day.year}",
        timezone=timezone,
        vara=f"{vara.english} ({vara.name.title()})",
        sunrise=label(sunrise),
        sunset=label(sunset),
        brahma_muhurta=Period(
            start=label(sunrise - 2 * night_muhurta), end=label(sunrise - night_muhurta)
        ),
        abhijit=Period(
            start=label(sunrise + 7 * day_muhurta), end=label(sunrise + 8 * day_muhurta)
        ),
        rahu_kaal=eighth(RAHU_KAAL[vara]),
        yamaganda=eighth(YAMAGANDA[vara]),
        gulika=eighth(GULIKA[vara]),
        choghadiya=tuple(choghadiya),
        horas=tuple(horas),
    )
