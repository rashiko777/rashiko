"""Shadbala: the six sources of a planet's strength (Brihat Parashara Hora Shastra).

STATUS: NOT YET VERIFIED against Jagannatha Hora. Only the Brihat Kundali shows it, and that is
not on sale until each component matches JH's Shadbala table for the reference charts
(docs/plans/kundli-milan-and-strength.md).
Every place where texts or programs differ is marked ``CONVENTION`` so that a mismatch found in
verification can be traced to one decision.

Values are in virupas (shashtiamsas); 60 virupas make one rupa.

1. **Sthana** (position): Uchcha (exaltation), Saptavargaja (dignity in seven divisions),
   Ojhayugma (odd/even signs), Kendradi (angular houses) and Drekkana.
2. **Dig** (direction): Jupiter and Mercury strongest in the 1st, the Sun and Mars in the 10th,
   Saturn in the 7th, the Moon and Venus in the 4th.
3. **Kala** (time): Nathonnatha (day/night), Paksha (lunar phase), Tribhaga (thirds of day and
   night), Abda, Masa, Vara and Hora (lords of year, month, weekday and hour), Ayana (declination).
4. **Chesta** (motion).
5. **Naisargika** (natural, fixed).
6. **Drik** (aspects received).
"""

import math
from typing import Final

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import julian_day_ut
from jyotish_engine.classical import dignity_table
from jyotish_engine.dignity import PLANETS, Relationship, compound_relationship, sign_lord
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import ChartFacts
from jyotish_engine.profile import VargaMethod
from jyotish_engine.varga import varga_sign

_FROZEN = ConfigDict(frozen=True, extra="forbid")

DEBILITATION_POINT: Final = {g: (30 * int(e.sign) + e.deep + 180) % 360
                             for g, e in dignity_table().exaltation.items()}  # fmt: skip
NAISARGIKA: Final = {Graha.SUN: 60.0, Graha.MOON: 51.43, Graha.VENUS: 42.86,
                     Graha.JUPITER: 34.29, Graha.MERCURY: 25.71, Graha.MARS: 17.14,
                     Graha.SATURN: 8.57}  # fmt: skip
REQUIRED_RUPAS: Final = {Graha.SUN: 5.0, Graha.MOON: 6.0, Graha.MARS: 5.0, Graha.MERCURY: 7.0,
                         Graha.JUPITER: 6.5, Graha.VENUS: 5.5, Graha.SATURN: 5.0}  # fmt: skip
SAPTAVARGA: Final = (1, 2, 3, 7, 9, 12, 30)
SAPTAVARGA_POINTS: Final = {Relationship.GREAT_FRIEND: 20.0, Relationship.FRIEND: 15.0,
                            Relationship.NEUTRAL: 10.0, Relationship.ENEMY: 4.0,
                            Relationship.GREAT_ENEMY: 2.0}  # fmt: skip
FEMININE: Final = (Graha.MOON, Graha.VENUS)
MALE: Final = (Graha.SUN, Graha.MARS, Graha.JUPITER)
NEUTER: Final = (Graha.MERCURY, Graha.SATURN)
DIG_STRONG_HOUSE: Final = {Graha.JUPITER: 1, Graha.MERCURY: 1, Graha.SUN: 10, Graha.MARS: 10,
                           Graha.SATURN: 7, Graha.MOON: 4, Graha.VENUS: 4}  # fmt: skip
DAY_STRONG: Final = (Graha.SUN, Graha.JUPITER, Graha.VENUS)
NIGHT_STRONG: Final = (Graha.MOON, Graha.MARS, Graha.SATURN)
WEEKDAY_LORDS: Final = (Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY, Graha.JUPITER,
                        Graha.VENUS, Graha.SATURN)  # fmt: skip
"""Sunday first."""
HORA_ORDER: Final = (Graha.SUN, Graha.VENUS, Graha.MERCURY, Graha.MOON, Graha.SATURN,
                     Graha.JUPITER, Graha.MARS)  # fmt: skip
"""Each hour's lord follows the previous in this (descending orbital) order."""
KALI_EPOCH_JD: Final = 588465.5
"""Start of the Kali Yuga (midnight at Ujjain, 18 February 3102 BCE), a Friday."""
OBLIQUITY: Final = 23.4367
"""CONVENTION: the ecliptic's tilt for declinations (some texts use 24 degrees)."""

# Mean longitudes (tropical, degrees) at J2000.0 and daily motion, for Chesta bala.
MEAN_ELEMENTS: Final = {Graha.SUN: (280.46646, 0.98564736), Graha.MERCURY: (252.25084, 4.09233445),
                        Graha.VENUS: (181.97973, 1.60213034), Graha.MARS: (355.43300, 0.52402068),
                        Graha.JUPITER: (34.35148, 0.08308529),
                        Graha.SATURN: (50.07747, 0.03345965)}  # fmt: skip
J2000: Final = 2451545.0


class ShadbalaInput(BaseModel):
    """What Shadbala needs from a chart (built by :func:`jyotish_engine.facts` callers)."""

    model_config = _FROZEN

    longitudes: dict[Graha, float]
    """Sidereal longitudes of Sun..Saturn."""
    speeds: dict[Graha, float]
    ayanamsa: float
    jd_ut: float
    house_middles: dict[int, float]
    """Middle (cusp) of each house, sidereal degrees."""
    bhava_of: dict[Graha, int]
    sunrise_jd: float
    """The sunrise that began the birth's Vedic day (so it is never after the birth)."""
    sunset_jd: float
    next_sunrise_jd: float
    weekday: int
    """Vedic weekday of birth (0 = Sunday), counted from sunrise."""


class PlanetStrength(BaseModel):
    model_config = _FROZEN

    components: dict[str, float]
    """Every sub-component in virupas, e.g. "uchcha", "saptavargaja", ..."""
    sthana: float
    dig: float
    kala: float
    chesta: float
    naisargika: float
    drik: float

    @property
    def total(self) -> float:
        return self.sthana + self.dig + self.kala + self.chesta + self.naisargika + self.drik

    @property
    def rupas(self) -> float:
        return self.total / 60


class Shadbala(BaseModel):
    model_config = _FROZEN

    planets: dict[Graha, PlanetStrength]

    def ratio(self, graha: Graha) -> float:
        """Strength as a multiple of the minimum the texts require (1.0 = just sufficient)."""
        return self.planets[graha].rupas / REQUIRED_RUPAS[graha]


def _distance(a: float, b: float) -> float:
    """Shortest arc between two longitudes, 0-180."""
    d = abs(a - b) % 360
    return 360 - d if d > 180 else d


def _sign(lon: float) -> Rashi:
    return Rashi(int(lon // 30) % 12)


# ------------------------------------------------------------------------------ sthana


def uchcha(g: Graha, lon: float) -> float:
    return _distance(lon, DEBILITATION_POINT[g]) / 3


def saptavargaja(g: Graha, lon: float, rasi_signs: dict[Graha, Rashi]) -> float:
    total = 0.0
    mt = dignity_table().moolatrikona[g]
    for division in SAPTAVARGA:
        # CONVENTION: Parashara's hora (Sun's and Moon's halves) for Shadbala, whatever the
        # chart's D2 setting; moolatrikona counts in the rasi chart only.
        sign = varga_sign(lon, division, VargaMethod.PARASHARA)
        deg = lon % 30
        if division == 1 and sign is mt.sign and mt.start <= deg < mt.end:
            total += 45
        elif sign_lord(sign) is g:
            total += 30
        else:
            lord = sign_lord(sign)
            relation = compound_relationship(g, lord, rasi_signs)
            total += SAPTAVARGA_POINTS[relation]
    return total


def ojhayugma(g: Graha, lon: float) -> float:
    rasi_odd = int(_sign(lon)) % 2 == 0  # Aries (0) is odd-numbered
    navamsa_odd = int(varga_sign(lon, 9, VargaMethod.PARASHARA)) % 2 == 0
    wants_odd = g not in FEMININE
    return 15.0 * ((rasi_odd == wants_odd) + (navamsa_odd == wants_odd))


def kendradi(house: int) -> float:
    if house in (1, 4, 7, 10):
        return 60.0
    if house in (2, 5, 8, 11):
        return 30.0
    return 15.0


def drekkana(g: Graha, lon: float) -> float:
    part = int(lon % 30 // 10)
    wanted = 0 if g in MALE else 1 if g in NEUTER else 2
    return 15.0 if part == wanted else 0.0


# ------------------------------------------------------------------------------ dig


def dig(g: Graha, lon: float, house_middles: dict[int, float]) -> float:
    weakest = (house_middles[DIG_STRONG_HOUSE[g]] + 180) % 360
    return _distance(lon, weakest) / 3


# ------------------------------------------------------------------------------ kala


def nathonnatha(g: Graha, x: ShadbalaInput) -> float:
    """CONVENTION: local midday is halfway between sunrise and sunset, midnight halfway between
    sunset and the next sunrise (or the previous sunset and this sunrise)."""
    if g is Graha.MERCURY:
        return 60.0
    if x.sunrise_jd <= x.jd_ut < x.sunset_jd:
        noon = (x.sunrise_jd + x.sunset_jd) / 2
        from_midday = abs(x.jd_ut - noon) / ((x.sunset_jd - x.sunrise_jd) / 2)  # 0 at noon
        unnata = 1 - from_midday / 2  # 1 at noon, 0.5 at sunrise/sunset
    else:
        start, end = x.sunset_jd, x.next_sunrise_jd
        midnight = (start + end) / 2
        from_midnight = abs(x.jd_ut - midnight) / ((end - start) / 2)  # 0 at midnight
        unnata = from_midnight / 2
    return 60 * unnata if g in DAY_STRONG else 60 * (1 - unnata)


def _elongation(x: ShadbalaInput) -> float:
    return _distance(x.longitudes[Graha.MOON], x.longitudes[Graha.SUN])


def is_benefic(g: Graha, x: ShadbalaInput) -> bool:
    """CONVENTION: Jupiter, Venus and Mercury benefic; the Moon benefic when waxing."""
    if g is Graha.MOON:
        return (x.longitudes[Graha.MOON] - x.longitudes[Graha.SUN]) % 360 < 180
    return g in (Graha.JUPITER, Graha.VENUS, Graha.MERCURY)


def paksha(g: Graha, x: ShadbalaInput) -> float:
    e = _elongation(x) / 3  # 0 at new Moon, 60 at full Moon
    value = e if is_benefic(g, x) or g is Graha.MOON else 60 - e
    return 2 * value if g is Graha.MOON else value  # CONVENTION: the Moon's is doubled


def tribhaga(g: Graha, x: ShadbalaInput) -> float:
    if g is Graha.JUPITER:
        return 60.0
    if x.sunrise_jd <= x.jd_ut < x.sunset_jd:
        part = int(3 * (x.jd_ut - x.sunrise_jd) / (x.sunset_jd - x.sunrise_jd))
        lords = (Graha.MERCURY, Graha.SUN, Graha.SATURN)
    else:
        start, end = x.sunset_jd, x.next_sunrise_jd
        part = int(3 * (x.jd_ut - start) / (end - start))
        lords = (Graha.MOON, Graha.VENUS, Graha.MARS)
    return 60.0 if lords[min(part, 2)] is g else 0.0


def _ahargana(x: ShadbalaInput) -> int:
    """Days from the Kali epoch to the birth's Vedic day (CONVENTION: civil count from midnight
    at Ujjain is approximated by the sunrise of the birth day)."""
    return math.floor(x.sunrise_jd - KALI_EPOCH_JD + 0.5)


def year_lord(x: ShadbalaInput) -> Graha:
    return WEEKDAY_LORDS[(5 + (_ahargana(x) // 360) * 3) % 7]  # the epoch was a Friday


def month_lord(x: ShadbalaInput) -> Graha:
    return WEEKDAY_LORDS[(5 + (_ahargana(x) // 30) * 2) % 7]


def hora_lord(x: ShadbalaInput) -> Graha:
    """CONVENTION: equal hours of 60 minutes from sunrise; the first is the weekday's lord."""
    hours = int((x.jd_ut - x.sunrise_jd) * 24)
    first = HORA_ORDER.index(WEEKDAY_LORDS[x.weekday])
    return HORA_ORDER[(first + hours) % 7]


def declination(tropical_longitude: float) -> float:
    return math.degrees(
        math.asin(math.sin(math.radians(OBLIQUITY)) * math.sin(math.radians(tropical_longitude)))
    )


def ayana(g: Graha, x: ShadbalaInput) -> float:
    dec = declination(x.longitudes[g] + x.ayanamsa)
    if g is Graha.MERCURY:
        dec = abs(dec)
    elif g in (Graha.MOON, Graha.SATURN):
        dec = -dec
    value = (OBLIQUITY + dec) / (2 * OBLIQUITY) * 60
    return 2 * value if g is Graha.SUN else value  # CONVENTION: the Sun's is doubled


def kala(g: Graha, x: ShadbalaInput) -> dict[str, float]:
    return {
        "nathonnatha": nathonnatha(g, x),
        "paksha": paksha(g, x),
        "tribhaga": tribhaga(g, x),
        "abda": 15.0 if year_lord(x) is g else 0.0,
        "masa": 30.0 if month_lord(x) is g else 0.0,
        "vara": 45.0 if WEEKDAY_LORDS[x.weekday] is g else 0.0,
        "hora": 60.0 if hora_lord(x) is g else 0.0,
        "ayana": ayana(g, x),
        # CONVENTION: Yuddha (planetary war) bala is not applied yet.
    }


# ------------------------------------------------------------------------------ chesta


def _mean(g: Graha, jd: float) -> float:
    start, daily = MEAN_ELEMENTS[g]
    return (start + daily * (jd - J2000)) % 360


def chesta(g: Graha, x: ShadbalaInput, ayana_bala: float, paksha_bala: float) -> float:
    """The Sun's equals its Ayana bala and the Moon's its Paksha bala. For the others, the
    classical chesta kendra: the sighrochcha less the mean of the mean and true planet (tropical,
    CONVENTION: simple linear mean elements)."""
    if g is Graha.SUN:
        return ayana_bala
    if g is Graha.MOON:
        return paksha_bala
    true = (x.longitudes[g] + x.ayanamsa) % 360
    if g in (Graha.MERCURY, Graha.VENUS):
        mean, sighra = _mean(Graha.SUN, x.jd_ut), _mean(g, x.jd_ut)
    else:
        mean, sighra = _mean(g, x.jd_ut), _mean(Graha.SUN, x.jd_ut)
    middle = (mean + true) / 2 if abs(mean - true) <= 180 else ((mean + true) / 2 + 180) % 360
    return _distance(sighra, middle) / 3


# ------------------------------------------------------------------------------ drik


def drishti(aspecting: Graha, distance: float) -> float:
    """Aspect value in virupas cast by ``aspecting`` on a point ``distance`` degrees ahead."""
    d = distance % 360
    if d < 30 or d > 300:
        value = 0.0
    elif d <= 60:
        value = (d - 30) / 2
    elif d <= 90:
        value = d - 60 + 15
    elif d <= 120:
        value = (120 - d) / 2 + 30
    elif d <= 150:
        value = 150 - d
    elif d <= 180:
        value = (d - 150) * 2
    else:
        value = (300 - d) / 2
    special = {Graha.MARS: ((90, 120), (210, 240), 15.0),
               Graha.JUPITER: ((120, 150), (240, 270), 30.0),
               Graha.SATURN: ((60, 90), (270, 300), 45.0)}.get(aspecting)  # fmt: skip
    if special and any(lo <= d <= hi for lo, hi in special[:2]):
        value += special[2]
    return min(value, 60.0)


def drik(g: Graha, x: ShadbalaInput) -> float:
    total = 0.0
    for other in PLANETS:
        if other is g:
            continue
        value = drishti(other, x.longitudes[g] - x.longitudes[other])
        total += value if is_benefic(other, x) else -value
    return total / 4


# ------------------------------------------------------------------------------ all


def build_shadbala(x: ShadbalaInput) -> Shadbala:
    rasi = {g: _sign(lon) for g, lon in x.longitudes.items()}
    result = {}
    for g in PLANETS:
        lon = x.longitudes[g]
        sthana = {
            "uchcha": uchcha(g, lon),
            "saptavargaja": saptavargaja(g, lon, rasi),
            "ojhayugma": ojhayugma(g, lon),
            "kendradi": kendradi(x.bhava_of[g]),
            "drekkana": drekkana(g, lon),
        }
        time = kala(g, x)
        motion = chesta(g, x, time["ayana"], time["paksha"])
        components = {**sthana, "dig": dig(g, lon, x.house_middles), **time, "chesta": motion,
                      "naisargika": NAISARGIKA[g], "drik": drik(g, x)}  # fmt: skip
        result[g] = PlanetStrength(
            components=components,
            sthana=sum(sthana.values()),
            dig=components["dig"],
            kala=sum(time.values()),
            chesta=motion,
            naisargika=NAISARGIKA[g],
            drik=components["drik"],
        )
    return Shadbala(planets=result)


def shadbala_input(facts: ChartFacts) -> ShadbalaInput:
    rows = facts.planet_table.planets
    p = facts.panchanga
    return ShadbalaInput(
        longitudes={g: rows[g].longitude for g in PLANETS},
        speeds={g: rows[g].speed for g in PLANETS},
        ayanamsa=facts.ayanamsa,
        jd_ut=facts.birth.jd_ut,
        house_middles={b.number: b.middle for b in facts.bhavas.houses},
        bhava_of={g: facts.bhava_of[g] for g in PLANETS},
        sunrise_jd=julian_day_ut(p.sunrise_utc),
        sunset_jd=julian_day_ut(p.sunset_utc),
        next_sunrise_jd=julian_day_ut(p.next_sunrise_utc),
        weekday=WEEKDAY_LORDS.index(p.vara.lord),
    )
