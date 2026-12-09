"""Nakshatras: the 27 lunar mansions of 13°20' each, divided into 4 padas of 3°20'."""

import math
from enum import IntEnum
from fractions import Fraction
from typing import Self

from pydantic import BaseModel, ConfigDict

from jyotish_engine.classical import vimshottari_table
from jyotish_engine.domain import Graha, normalize_degrees

NAKSHATRA_COUNT = 27
PADAS_PER_NAKSHATRA = 4
NAKSHATRA_SPAN = 360 / NAKSHATRA_COUNT  # 13°20'

# (canonical English spelling, *aliases: common spellings and Jagannatha Hora abbreviations)
_NAMES: tuple[tuple[str, ...], ...] = (
    ("Ashwini", "Aswini", "Asvini", "Aswi"),
    ("Bharani", "Bhar"),
    ("Krittika", "Kritika", "Krittikaa", "Krit"),
    ("Rohini", "Rohi"),
    ("Mrigashira", "Mrigasira", "Mrigashirsha", "Mrig"),
    ("Ardra", "Aridra", "Arudra", "Ardr"),
    ("Punarvasu", "Puna"),
    ("Pushya", "Pushyami", "Pooya", "Push"),
    ("Ashlesha", "Aslesha", "Ashlesa", "Asre", "Asle"),
    ("Magha", "Makha", "Magh"),
    ("Purva Phalguni", "Poorva Phalguni", "Pubba", "PPha"),
    ("Uttara Phalguni", "Uttaraphalguni", "Uttara", "UPha"),
    ("Hasta", "Hast"),
    ("Chitra", "Chitta", "Chit"),
    ("Swati", "Svati", "Swat"),
    ("Vishakha", "Visakha", "Visa"),
    ("Anuradha", "Anur"),
    ("Jyeshtha", "Jyestha", "Jyeshta", "Jye"),
    ("Mula", "Moola", "Mool"),
    ("Purva Ashadha", "Purvashadha", "Poorvashadha", "PSha"),
    ("Uttara Ashadha", "Uttarashadha", "USha"),
    ("Shravana", "Sravana", "Srav"),
    ("Dhanishta", "Dhanishtha", "Sravishtha", "Dhan"),
    ("Shatabhisha", "Satabhisha", "Shatabhishak", "Sata"),
    ("Purva Bhadrapada", "Poorvabhadra", "Purvabhadra", "PBha"),
    ("Uttara Bhadrapada", "Uttarabhadra", "UBha"),
    ("Revati", "Revathi", "Reva"),
)


def _normal(name: str) -> str:
    return "".join(name.split()).casefold()


class Nakshatra(IntEnum):
    """The 27 nakshatras; value is the index from Ashwini (0) at sidereal 0° Aries."""

    ASHWINI = 0
    BHARANI = 1
    KRITTIKA = 2
    ROHINI = 3
    MRIGASHIRA = 4
    ARDRA = 5
    PUNARVASU = 6
    PUSHYA = 7
    ASHLESHA = 8
    MAGHA = 9
    PURVA_PHALGUNI = 10
    UTTARA_PHALGUNI = 11
    HASTA = 12
    CHITRA = 13
    SWATI = 14
    VISHAKHA = 15
    ANURADHA = 16
    JYESHTHA = 17
    MULA = 18
    PURVA_ASHADHA = 19
    UTTARA_ASHADHA = 20
    SHRAVANA = 21
    DHANISHTA = 22
    SHATABHISHA = 23
    PURVA_BHADRAPADA = 24
    UTTARA_BHADRAPADA = 25
    REVATI = 26

    @property
    def english(self) -> str:
        return _NAMES[self][0]

    @property
    def lord(self) -> Graha:
        """Vimshottari lord: the 9-lord cycle repeats three times through the 27 nakshatras."""
        periods = vimshottari_table().periods
        return periods[self % len(periods)].lord

    @classmethod
    def from_name(cls, name: str) -> Self:
        """Look up by canonical name, common spelling, or Jagannatha Hora abbreviation."""
        key = _normal(name)
        for nakshatra in cls:
            if key in (_normal(alias) for alias in _NAMES[nakshatra]):
                return nakshatra
        raise ValueError(f"Unknown nakshatra name: {name!r}")


class NakshatraPosition(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    nakshatra: Nakshatra
    pada: int
    """1-4."""
    fraction_left: float
    """Portion of the nakshatra still to be traversed, (0, 1]. Drives the Vimshottari balance."""


def nakshatra_position(longitude: float) -> NakshatraPosition:
    """Nakshatra, pada and fraction remaining for a sidereal longitude."""
    lon = normalize_degrees(longitude)
    # Decide the pada with exact rational arithmetic on the float actually given: float
    # subtraction misplaced exact boundaries (180° = Chitra pada 3 came out as pada 2).
    total_padas = NAKSHATRA_COUNT * PADAS_PER_NAKSHATRA
    absolute_pada = min(total_padas - 1, math.floor(Fraction(lon) * total_padas / 360))
    index, pada_index = divmod(absolute_pada, PADAS_PER_NAKSHATRA)
    traversed = lon * NAKSHATRA_COUNT / 360 - index
    return NakshatraPosition(
        nakshatra=Nakshatra(index),
        pada=pada_index + 1,
        fraction_left=min(1.0, max(1e-15, 1 - traversed)),
    )
