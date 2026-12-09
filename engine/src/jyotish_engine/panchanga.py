"""Panchanga: the five limbs of the Vedic day — tithi, vara, nakshatra, yoga, karana.

* Tithi: each 12° of Moon-Sun elongation (30 per lunar month, 15 per paksha).
* Yoga: each 13°20' of sidereal Sun+Moon (27).
* Karana: half a tithi (6°); a fixed first karana, 7 movable ones cycling 8 times, 3 fixed last.
* Vara: weekday, but the Vedic day runs sunrise to sunrise.

Boundaries are decided with exact rational arithmetic (see :mod:`jyotish_engine.nakshatra`).
"""

import datetime as dt
import math
from enum import IntEnum, StrEnum
from fractions import Fraction
from typing import Self

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import BirthMoment, julian_day_ut, utc_from_julian_day
from jyotish_engine.domain import Graha, normalize_degrees
from jyotish_engine.ephemeris import BodyPosition, Ephemeris
from jyotish_engine.nakshatra import Nakshatra, nakshatra_position
from jyotish_engine.profile import CalculationProfile

_FROZEN = ConfigDict(frozen=True, extra="forbid")


def _key(name: str) -> str:
    return "".join(name.split()).casefold()


def _segment(angle: float, count: int) -> tuple[int, float]:
    """Index of ``angle`` in ``count`` equal segments of the circle, and the fraction left."""
    value = Fraction(normalize_degrees(angle)) * count / 360
    index = min(count - 1, math.floor(value))
    return index, float(min(Fraction(1), max(Fraction(1, 10**15), 1 - (value - index))))


# --------------------------------------------------------------------------- tithi


class Paksha(StrEnum):
    SHUKLA = "Shukla"
    """Waxing fortnight."""
    KRISHNA = "Krishna"
    """Waning fortnight."""


_TITHI_NAMES: tuple[tuple[str, ...], ...] = (
    ("Pratipada", "Prathama", "Padyami", "Pratipat"),
    ("Dwitiya", "Dvitiya", "Vidiya"),
    ("Tritiya", "Thritiya", "Tadiya"),
    ("Chaturthi", "Chavithi"),
    ("Panchami",),
    ("Shashthi", "Shashti", "Sashti", "Shasti"),
    ("Saptami",),
    ("Ashtami",),
    ("Navami",),
    ("Dashami", "Dasami"),
    ("Ekadashi", "Ekadasi"),
    ("Dwadashi", "Dvadasi", "Dwadasi"),
    ("Trayodashi", "Trayodasi"),
    ("Chaturdashi", "Chaturdasi"),
)
_PURNIMA = ("Purnima", "Poornima", "Pournami", "Purnimasi")
_AMAVASYA = ("Amavasya", "Amavasi", "Amavas")
_PAKSHA_ALIASES = {
    Paksha.SHUKLA: ("Shukla", "Sukla", "Shukl"),
    Paksha.KRISHNA: ("Krishna", "Krsna", "Bahula", "Krishn"),
}


class TithiInfo(BaseModel):
    model_config = _FROZEN

    number: int
    """1-30: 1-15 Shukla Pratipada..Purnima, 16-30 Krishna Pratipada..Amavasya."""
    paksha: Paksha
    name: str
    fraction_left: float

    @property
    def display(self) -> str:
        return self.name if self.number in (15, 30) else f"{self.paksha.value} {self.name}"


def tithi_of(sun: float, moon: float) -> TithiInfo:
    index, left = _segment(moon - sun, 30)
    paksha = Paksha.SHUKLA if index < 15 else Paksha.KRISHNA
    within = index % 15
    if within == 14:
        name = _PURNIMA[0] if paksha is Paksha.SHUKLA else _AMAVASYA[0]
    else:
        name = _TITHI_NAMES[within][0]
    return TithiInfo(number=index + 1, paksha=paksha, name=name, fraction_left=left)


def parse_tithi(text: str) -> int:
    """Tithi number (1-30) from text like "Shukla Shashthi", "Sukla Shashthi", "Purnima"."""
    words = text.split()
    if len(words) == 1:
        if _key(words[0]) in map(_key, _PURNIMA):
            return 15
        if _key(words[0]) in map(_key, _AMAVASYA):
            return 30
        raise ValueError(f"Ambiguous or unknown tithi (missing paksha?): {text!r}")
    if len(words) != 2:
        raise ValueError(f"Unknown tithi: {text!r}")
    paksha = next((p for p, a in _PAKSHA_ALIASES.items() if _key(words[0]) in map(_key, a)), None)
    if paksha is None:
        raise ValueError(f"Unknown paksha in tithi: {text!r}")
    for index, aliases in enumerate(_TITHI_NAMES):
        if _key(words[1]) in map(_key, aliases):
            return index + 1 + (15 if paksha is Paksha.KRISHNA else 0)
    final = _PURNIMA if paksha is Paksha.SHUKLA else _AMAVASYA
    if _key(words[1]) in map(_key, final):
        return 15 if paksha is Paksha.SHUKLA else 30
    raise ValueError(f"Unknown tithi: {text!r}")


# --------------------------------------------------------------------------- yoga

_YOGA_NAMES: tuple[tuple[str, ...], ...] = (
    ("Vishkambha", "Vishkumbha"),
    ("Priti", "Preeti"),
    ("Ayushman",),
    ("Saubhagya", "Soubhagya"),
    ("Shobhana", "Sobhana"),
    ("Atiganda",),
    ("Sukarma",),
    ("Dhriti", "Dhrithi"),
    ("Shula", "Soola", "Shoola"),
    ("Ganda",),
    ("Vriddhi", "Vridhi"),
    ("Dhruva",),
    ("Vyaghata",),
    ("Harshana",),
    ("Vajra",),
    ("Siddhi",),
    ("Vyatipata",),
    ("Variyan", "Variyana"),
    ("Parigha",),
    ("Shiva", "Siva"),
    ("Siddha",),
    ("Sadhya",),
    ("Shubha", "Subha"),
    ("Shukla", "Sukla"),
    ("Brahma",),
    ("Indra", "Aindra"),
    ("Vaidhriti", "Vaidhruti"),
)


class Yoga(IntEnum):
    VISHKAMBHA = 0
    PRITI = 1
    AYUSHMAN = 2
    SAUBHAGYA = 3
    SHOBHANA = 4
    ATIGANDA = 5
    SUKARMA = 6
    DHRITI = 7
    SHULA = 8
    GANDA = 9
    VRIDDHI = 10
    DHRUVA = 11
    VYAGHATA = 12
    HARSHANA = 13
    VAJRA = 14
    SIDDHI = 15
    VYATIPATA = 16
    VARIYAN = 17
    PARIGHA = 18
    SHIVA = 19
    SIDDHA = 20
    SADHYA = 21
    SHUBHA = 22
    SHUKLA = 23
    BRAHMA = 24
    INDRA = 25
    VAIDHRITI = 26

    @property
    def english(self) -> str:
        return _YOGA_NAMES[self][0]

    @classmethod
    def from_name(cls, name: str) -> Self:
        for yoga in cls:
            if _key(name) in map(_key, _YOGA_NAMES[yoga]):
                return yoga
        raise ValueError(f"Unknown yoga name: {name!r}")


class YogaInfo(BaseModel):
    model_config = _FROZEN

    yoga: Yoga
    fraction_left: float


def yoga_of(sun: float, moon: float) -> YogaInfo:
    """Yoga from sidereal Sun + Moon (depends on the ayanamsa, unlike tithi)."""
    index, left = _segment(sun + moon, 27)
    return YogaInfo(yoga=Yoga(index), fraction_left=left)


# --------------------------------------------------------------------------- karana


class Karana(StrEnum):
    BAVA = "Bava"
    BALAVA = "Balava"
    KAULAVA = "Kaulava"
    TAITILA = "Taitila"
    GARAJA = "Garaja"
    VANIJA = "Vanija"
    VISHTI = "Vishti"
    SHAKUNI = "Shakuni"
    CHATUSHPADA = "Chatushpada"
    NAGA = "Naga"
    KIMSTUGHNA = "Kimstughna"

    @classmethod
    def from_name(cls, name: str) -> Self:
        for karana in cls:
            if _key(name) in map(_key, (karana.value, *_KARANA_ALIASES.get(karana.value, ()))):
                return karana
        raise ValueError(f"Unknown karana name: {name!r}")


_KARANA_ALIASES: dict[str, tuple[str, ...]] = {
    "Kaulava": ("Koulava",),
    "Taitila": ("Taitula", "Taitil"),
    "Garaja": ("Gara", "Garija"),
    "Vanija": ("Vanij", "Banija"),
    "Vishti": ("Bhadra", "Visti"),
    "Shakuni": ("Sakuni", "Sakuna"),
    "Chatushpada": ("Chatushpad", "Catuspada"),
    "Naga": ("Nagava",),
    "Kimstughna": ("Kintughna", "Kimstughna"),
}
_MOVABLE = (
    Karana.BAVA,
    Karana.BALAVA,
    Karana.KAULAVA,
    Karana.TAITILA,
    Karana.GARAJA,
    Karana.VANIJA,
    Karana.VISHTI,
)


def karana_of(sun: float, moon: float) -> Karana:
    index, _ = _segment(moon - sun, 60)
    if index == 0:
        return Karana.KIMSTUGHNA
    if index >= 57:
        return (Karana.SHAKUNI, Karana.CHATUSHPADA, Karana.NAGA)[index - 57]
    return _MOVABLE[(index - 1) % 7]


# --------------------------------------------------------------------------- vara

_VARA_ENGLISH = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")


class Vara(IntEnum):
    RAVIVARA = 0
    SOMAVARA = 1
    MANGALAVARA = 2
    BUDHAVARA = 3
    GURUVARA = 4
    SHUKRAVARA = 5
    SHANIVARA = 6

    @property
    def english(self) -> str:
        return _VARA_ENGLISH[self]

    @property
    def lord(self) -> Graha:
        return (
            Graha.SUN,
            Graha.MOON,
            Graha.MARS,
            Graha.MERCURY,
            Graha.JUPITER,
            Graha.VENUS,
            Graha.SATURN,
        )[self]

    @classmethod
    def from_name(cls, name: str) -> Self:
        for vara in cls:
            if _key(name) in (_key(vara.english), _key(vara.name)):
                return vara
        raise ValueError(f"Unknown vara name: {name!r}")


def vara_of(local_date: dt.date, birth_utc: dt.datetime, sunrise_utc: dt.datetime) -> Vara:
    """Vedic weekday: a birth before that date's sunrise belongs to the previous day."""
    day = local_date - dt.timedelta(days=1) if birth_utc < sunrise_utc else local_date
    return Vara((day.weekday() + 1) % 7)  # Python: Monday=0; Vara: Sunday=0


# --------------------------------------------------------------------------- full panchanga


class Panchanga(BaseModel):
    model_config = _FROZEN

    tithi: TithiInfo
    vara: Vara
    nakshatra: Nakshatra
    nakshatra_fraction_left: float
    yoga: YogaInfo
    karana: Karana
    sunrise_utc: dt.datetime
    """Sunrise that began the Vedic day of the birth."""
    sunset_utc: dt.datetime
    next_sunrise_utc: dt.datetime
    sunrise_local: dt.time
    sunset_local: dt.time


def _local_time(utc: dt.datetime, offset: dt.timedelta) -> dt.time:
    local = utc.astimezone(dt.timezone(offset)) + dt.timedelta(microseconds=500_000)
    return local.time().replace(microsecond=0, tzinfo=None)


def build_panchanga(
    moment: BirthMoment,
    latitude: float,
    longitude: float,
    positions: dict[Graha, BodyPosition],
    ephemeris: Ephemeris,
    profile: CalculationProfile,
) -> Panchanga:
    sun, moon = positions[Graha.SUN].longitude, positions[Graha.MOON].longitude

    local_midnight = dt.datetime.combine(
        moment.local_date, dt.time(0), tzinfo=dt.timezone(moment.utc_offset)
    )
    jd_midnight = julian_day_ut(local_midnight)
    date_sunrise_jd = ephemeris.next_sunrise(jd_midnight, latitude, longitude, profile)
    if moment.jd_ut < date_sunrise_jd:  # born before sunrise: still the previous Vedic day
        sunrise_jd = ephemeris.next_sunrise(jd_midnight - 1, latitude, longitude, profile)
        next_sunrise_jd = date_sunrise_jd
    else:
        sunrise_jd = date_sunrise_jd
        next_sunrise_jd = ephemeris.next_sunrise(sunrise_jd + 0.01, latitude, longitude, profile)
    sunset_jd = ephemeris.next_sunset(sunrise_jd, latitude, longitude, profile)

    sunrise = utc_from_julian_day(sunrise_jd)
    sunset = utc_from_julian_day(sunset_jd)
    moon_nakshatra = nakshatra_position(moon)
    return Panchanga(
        tithi=tithi_of(sun, moon),
        vara=vara_of(moment.local_date, moment.utc, utc_from_julian_day(date_sunrise_jd)),
        nakshatra=moon_nakshatra.nakshatra,
        nakshatra_fraction_left=moon_nakshatra.fraction_left,
        yoga=yoga_of(sun, moon),
        karana=karana_of(sun, moon),
        sunrise_utc=sunrise,
        sunset_utc=sunset,
        next_sunrise_utc=utc_from_julian_day(next_sunrise_jd),
        sunrise_local=_local_time(sunrise, moment.utc_offset),
        sunset_local=_local_time(sunset, moment.utc_offset),
    )
