"""Bhava (house) chart: houses as unequal or shifted arcs, unlike the whole-sign rasi chart.

Each bhava has a *start* (sandhi), *middle* (madhya, its strongest point) and *end*. The system
comes from the calculation profile (:class:`~jyotish_engine.profile.BhavaSystem`):

* ``equal``: twelve 30° houses, the Lagna in the middle of the 1st.
* ``sripati``: the middles of houses 1, 4, 7, 10 are the Lagna, the IC (MC + 180°), the
  descendant and the midheaven (MC); each quadrant between them is split in three equal parts for
  the other middles; every house starts halfway between its middle and the previous one.
"""

from fractions import Fraction

from pydantic import BaseModel, ConfigDict

from jyotish_engine.domain import normalize_degrees
from jyotish_engine.ephemeris import Angles
from jyotish_engine.profile import BhavaSystem

__all__ = ["Bhava", "Bhavas", "build_bhavas"]


class Bhava(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    number: int
    start: float
    middle: float
    end: float

    @property
    def width(self) -> float:
        return (self.end - self.start) % 360

    def contains(self, longitude: float) -> bool:
        offset = (Fraction(longitude) - Fraction(self.start)) % 360
        return offset < (Fraction(self.end) - Fraction(self.start)) % 360


class Bhavas(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    system: BhavaSystem
    houses: tuple[Bhava, ...]

    def house_of(self, longitude: float) -> int:
        for bhava in self.houses:
            if bhava.contains(longitude):
                return bhava.number
        raise AssertionError("bhavas must cover the zodiac")  # pragma: no cover


def _arc(a: float, b: float) -> float:
    """Forward arc from a to b, [0, 360)."""
    return (b - a) % 360


def _sripati_middles(asc: float, mc: float) -> list[float]:
    angles = {1: asc, 4: mc + 180, 7: asc + 180, 10: mc}
    middles = [0.0] * 12
    for first, last in ((1, 4), (4, 7), (7, 10), (10, 13)):
        start, end = angles[first], angles[last if last != 13 else 1]
        step = _arc(start, end) / 3
        for k in range(3):
            middles[(first - 1 + k) % 12] = normalize_degrees(start + k * step)
    return middles


def build_bhavas(angles: Angles, system: BhavaSystem) -> Bhavas:
    asc = angles.ascendant
    if system is BhavaSystem.EQUAL:
        middles = [normalize_degrees(asc + 30 * i) for i in range(12)]
    else:
        middles = _sripati_middles(asc, angles.midheaven)
    starts = [
        normalize_degrees(middles[i - 1] + _arc(middles[i - 1], middles[i]) / 2) for i in range(12)
    ]
    houses = tuple(
        Bhava(number=i + 1, start=starts[i], middle=middles[i], end=starts[(i + 1) % 12])
        for i in range(12)
    )
    return Bhavas(system=system, houses=houses)
