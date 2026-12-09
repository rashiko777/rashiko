"""Combustion (asta): a planet within its orb of the Sun loses strength.

Orbs and citation: ``data/combustion.yaml``. The distance is the shorter arc between the two
sidereal longitudes, compared exactly (no floating-point rounding at the orb).
"""

from fractions import Fraction

from jyotish_engine.classical import combustion_table
from jyotish_engine.domain import Graha

__all__ = ["angular_distance", "combustion_orb", "is_combust"]


def combustion_orb(planet: Graha, *, retrograde: bool) -> float | None:
    """Orb in degrees, or None for bodies that are never combust (Sun, Rahu, Ketu)."""
    orb = combustion_table().orbs.get(planet)
    if orb is None:
        return None
    if retrograde and orb.retrograde is not None:
        return orb.retrograde
    return orb.direct


def angular_distance(a: float, b: float) -> Fraction:
    """Shorter arc between two longitudes, in degrees (0-180), computed exactly."""
    diff = (Fraction(a) - Fraction(b)) % 360
    return min(diff, 360 - diff)


def is_combust(planet: Graha, longitude: float, sun_longitude: float, *, retrograde: bool) -> bool:
    orb = combustion_orb(planet, retrograde=retrograde)
    return orb is not None and angular_distance(longitude, sun_longitude) <= Fraction(orb)
