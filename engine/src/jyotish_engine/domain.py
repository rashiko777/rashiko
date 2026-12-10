"""Core vocabulary of Jyotish: the nine grahas and twelve rashis.

These are structural facts that never change, so they are enums rather than data files.
"""

import math
from enum import IntEnum, StrEnum
from fractions import Fraction
from typing import Self

VARGA_DIVISIONS: tuple[int, ...] = (
    1,
    2,
    3,
    4,
    5,
    6,
    7,
    8,
    9,
    10,
    11,
    12,
    16,
    20,
    24,
    27,
    30,
    40,
    45,
    60,
)
"""Divisional charts supported (D1 = rashi chart)."""


class Graha(StrEnum):
    """The nine grahas, in the traditional weekday-lord order followed by the lunar nodes."""

    SUN = "Sun"
    MOON = "Moon"
    MARS = "Mars"
    MERCURY = "Mercury"
    JUPITER = "Jupiter"
    VENUS = "Venus"
    SATURN = "Saturn"
    RAHU = "Rahu"
    KETU = "Ketu"


class WesternBody(StrEnum):
    """The ten bodies of Western astrology (tropical zodiac): no nodes, with the outer planets."""

    SUN = "Sun"
    MOON = "Moon"
    MERCURY = "Mercury"
    VENUS = "Venus"
    MARS = "Mars"
    JUPITER = "Jupiter"
    SATURN = "Saturn"
    URANUS = "Uranus"
    NEPTUNE = "Neptune"
    PLUTO = "Pluto"


_RASHI_NAMES: tuple[tuple[str, str, str], ...] = (
    # (English, Sanskrit, Jagannatha Hora abbreviation)
    ("Aries", "Mesha", "Ar"),
    ("Taurus", "Vrishabha", "Ta"),
    ("Gemini", "Mithuna", "Ge"),
    ("Cancer", "Karka", "Cn"),
    ("Leo", "Simha", "Le"),
    ("Virgo", "Kanya", "Vi"),
    ("Libra", "Tula", "Li"),
    ("Scorpio", "Vrischika", "Sc"),
    ("Sagittarius", "Dhanu", "Sg"),
    ("Capricorn", "Makara", "Cp"),
    ("Aquarius", "Kumbha", "Aq"),
    ("Pisces", "Meena", "Pi"),
)


class Rashi(IntEnum):
    """The twelve sidereal signs of 30° each. The value is the sign index (Aries = 0)."""

    ARIES = 0
    TAURUS = 1
    GEMINI = 2
    CANCER = 3
    LEO = 4
    VIRGO = 5
    LIBRA = 6
    SCORPIO = 7
    SAGITTARIUS = 8
    CAPRICORN = 9
    AQUARIUS = 10
    PISCES = 11

    @property
    def english(self) -> str:
        return _RASHI_NAMES[self][0]

    @property
    def sanskrit(self) -> str:
        return _RASHI_NAMES[self][1]

    @classmethod
    def of(cls, longitude: float) -> Self:
        """The sign containing a sidereal longitude (any real number; wrapped to 0-360)."""
        # Exact arithmetic: x / 30 in floats can round up across a sign boundary.
        return cls(math.floor(Fraction(normalize_degrees(longitude)) / 30) % 12)

    @classmethod
    def from_name(cls, name: str) -> Self:
        """Look up by English name, Sanskrit name, or Jagannatha Hora abbreviation (any case)."""
        key = name.strip().casefold()
        for rashi in cls:
            if key in (alias.casefold() for alias in _RASHI_NAMES[rashi]):
                return rashi
        raise ValueError(f"Unknown rashi name: {name!r}")


def normalize_degrees(angle: float) -> float:
    """Wrap an angle into [0, 360)."""
    wrapped = math.fmod(angle, 360.0)
    if wrapped < 0:
        wrapped += 360.0
    return 0.0 if wrapped >= 360.0 else wrapped


def deg_in_sign(longitude: float) -> float:
    """Degrees within the sign, in [0, 30)."""
    return normalize_degrees(longitude) - 30 * Rashi.of(longitude)
