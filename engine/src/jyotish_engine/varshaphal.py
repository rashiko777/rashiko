"""Varshaphal (Tajika annual charts): the chart cast for the moment the Sun returns to its natal
sidereal longitude each year, with the Muntha, the five office-bearers and the Mudda dasha.

NOT YET VERIFIED against Jagannatha Hora; choices that differ between schools are marked
CONVENTION. Sources: Tajika Neelakanthi (Varsha tantra), as summarised in standard manuals.

- The annual chart is cast for the birth place (CONVENTION: JH's default; some use residence).
- The year's length for the Mudda dasha is the sidereal year, 365.2564 days (CONVENTION; some
  use 360 days).
- The year lord (Varsheshwara) is chosen from the five office-bearers by Pancha-vargiya bala;
  that is not computed yet, so the five are listed.
"""

import datetime as dt
import math

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import utc_from_julian_day
from jyotish_engine.dignity import sign_lord
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.nakshatra import nakshatra_position
from jyotish_engine.profile import CalculationProfile

_FROZEN = ConfigDict(frozen=True, extra="forbid")
SIDEREAL_YEAR = 365.256363
MUDDA_ORDER = (
    Graha.SUN, Graha.MOON, Graha.MARS, Graha.RAHU, Graha.JUPITER,
    Graha.SATURN, Graha.MERCURY, Graha.KETU, Graha.VENUS,
)  # fmt: skip
VIMSHOTTARI_YEARS = {
    Graha.SUN: 6, Graha.MOON: 10, Graha.MARS: 7, Graha.RAHU: 18, Graha.JUPITER: 16,
    Graha.SATURN: 19, Graha.MERCURY: 17, Graha.KETU: 7, Graha.VENUS: 20,
}  # fmt: skip
TRI_RASHI = {  # element of the annual Lagna -> (lord by day, lord by night). CONVENTION
    0: (Graha.SUN, Graha.JUPITER),  # fire: Aries, Leo, Sagittarius
    1: (Graha.VENUS, Graha.MOON),  # earth: Taurus, Virgo, Capricorn
    2: (Graha.SATURN, Graha.MERCURY),  # air: Gemini, Libra, Aquarius
    3: (Graha.VENUS, Graha.MARS),  # water: Cancer, Scorpio, Pisces
}


class MuddaPeriod(BaseModel):
    model_config = _FROZEN

    lord: Graha
    start_jd: float
    end_jd: float


class AnnualChart(BaseModel):
    model_config = _FROZEN

    age: int
    """Completed years at the start of this annual chart (0 is the birth year)."""
    start_jd: float
    """The Varsha pravesh: the Sun back at its natal longitude."""
    end_jd: float
    lagna: float
    longitudes: dict[Graha, float]
    retrograde: dict[Graha, bool]
    day_birth: bool
    """The Sun above the horizon at the Varsha pravesh (houses 7-12 of the annual chart)."""
    muntha: Rashi
    officials: dict[str, Graha]
    """The five office-bearers (pancha-adhikari) from which the year lord is chosen."""
    mudda: tuple[MuddaPeriod, ...]

    @property
    def lagna_sign(self) -> Rashi:
        return Rashi.of(self.lagna)

    def sign(self, g: Graha) -> Rashi:
        return Rashi.of(self.longitudes[g])

    def house(self, g: Graha) -> int:
        return (int(self.sign(g)) - int(self.lagna_sign)) % 12 + 1

    @property
    def muntha_house(self) -> int:
        return (int(self.muntha) - int(self.lagna_sign)) % 12 + 1

    @property
    def start(self) -> dt.datetime:
        return utc_from_julian_day(self.start_jd)


def _diff(a: float, b: float) -> float:
    """Signed shortest arc a - b in degrees (-180, 180]."""
    d = (a - b) % 360
    return d - 360 if d > 180 else d


def solar_return(
    ephemeris: Ephemeris, profile: CalculationProfile, natal_sun: float, near_jd: float
) -> float:
    """The moment near ``near_jd`` when the Sun's sidereal longitude equals ``natal_sun``."""
    jd = near_jd
    for _ in range(8):  # Newton steps; the Sun moves about 0.9856 deg/day
        pos = ephemeris.position(jd, Graha.SUN, profile)
        step = _diff(natal_sun, pos.longitude) / (pos.speed or 0.9856)
        jd += step
        if abs(step) < 1e-7:
            break
    return jd


def mudda_dasha(
    natal_moon: float, age: int, start_jd: float, length: float
) -> tuple[MuddaPeriod, ...]:
    """Tajika Mudda (Vimshottari compressed into one year): the first lord is found by counting
    the natal nakshatra (Ashwini = 1), adding the completed years, subtracting 2 and dividing by
    9; the remainder gives the lord in the order Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury,
    Ketu, Venus (remainder 1 = Sun, 0 = Venus)."""
    nakshatra = int(nakshatra_position(natal_moon).nakshatra) + 1
    first = (nakshatra + age - 2) % 9
    index = (first - 1) % 9
    periods = []
    jd = start_jd
    for k in range(9):
        lord = MUDDA_ORDER[(index + k) % 9]
        span = length * VIMSHOTTARI_YEARS[lord] / 120
        periods.append(MuddaPeriod(lord=lord, start_jd=jd, end_jd=jd + span))
        jd += span
    return tuple(periods)


def annual_chart(
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    *,
    birth_jd: float,
    natal_sun: float,
    natal_moon: float,
    natal_lagna: float,
    latitude: float,
    longitude: float,
    age: int,
) -> AnnualChart:
    start = solar_return(ephemeris, profile, natal_sun, birth_jd + age * SIDEREAL_YEAR)
    end = solar_return(ephemeris, profile, natal_sun, birth_jd + (age + 1) * SIDEREAL_YEAR)
    positions = ephemeris.positions(start, profile)
    lagna = ephemeris.ascendant(start, latitude, longitude, profile)
    lagna_sign = Rashi.of(lagna)
    sun_house = (int(Rashi.of(positions[Graha.SUN].longitude)) - int(lagna_sign)) % 12 + 1
    day = sun_house >= 7
    muntha = Rashi((int(Rashi.of(natal_lagna)) + age) % 12)
    moon_sign = Rashi.of(positions[Graha.MOON].longitude)
    sun_sign = Rashi.of(positions[Graha.SUN].longitude)
    officials = {
        "Lord of the birth Lagna": sign_lord(Rashi.of(natal_lagna)),
        "Lord of the year's Lagna": sign_lord(lagna_sign),
        "Lord of the Muntha": sign_lord(muntha),
        "Tri-rashi lord": TRI_RASHI[int(lagna_sign) % 4][0 if day else 1],
        "Lord of the Sun's or Moon's sign": sign_lord(sun_sign if day else moon_sign),
    }
    return AnnualChart(
        age=age,
        start_jd=start,
        end_jd=end,
        lagna=lagna,
        longitudes={g: p.longitude for g, p in positions.items()},
        retrograde={g: p.retrograde for g, p in positions.items()},
        day_birth=day,
        muntha=muntha,
        officials=officials,
        mudda=mudda_dasha(natal_moon, age, start, end - start),
    )


def age_at(birth_jd: float, jd: float) -> int:
    return max(0, math.floor((jd - birth_jd) / SIDEREAL_YEAR))
