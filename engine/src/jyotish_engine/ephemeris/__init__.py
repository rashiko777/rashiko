"""Ephemeris port: the engine's only access to astronomical positions.

Calculators depend on the :class:`Ephemeris` protocol, not on a concrete library, so the
licence-bound Swiss Ephemeris (ADR-0003) is confined to :mod:`jyotish_engine.ephemeris.swiss`.
"""

from typing import Protocol

from pydantic import BaseModel, ConfigDict

from jyotish_engine.domain import Graha, WesternBody
from jyotish_engine.profile import CalculationProfile


class BodyPosition(BaseModel):
    """Sidereal geocentric ecliptic position of one graha."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    longitude: float
    """Sidereal longitude in degrees, [0, 360)."""
    latitude: float
    """Ecliptic latitude in degrees."""
    speed: float
    """Daily motion in longitude, degrees/day. Negative = retrograde."""
    distance: float = 0.0
    """Distance from the Earth's centre in astronomical units (0 where not known)."""

    @property
    def retrograde(self) -> bool:
        return self.speed < 0


class Angles(BaseModel):
    """Sidereal longitudes of the chart's angles, degrees [0, 360)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    ascendant: float
    midheaven: float


class Ephemeris(Protocol):
    def positions(self, jd_ut: float, profile: CalculationProfile) -> dict[Graha, BodyPosition]:
        """Positions of all nine grahas at a Julian Day (UT)."""
        ...

    def position(self, jd_ut: float, graha: Graha, profile: CalculationProfile) -> BodyPosition:
        """Position of one graha (cheaper than :meth:`positions` when only one is needed)."""
        ...

    def ayanamsa(self, jd_ut: float, profile: CalculationProfile) -> float:
        """Ayanamsa in degrees at a Julian Day (UT)."""
        ...

    def ascendant(
        self, jd_ut: float, latitude: float, longitude: float, profile: CalculationProfile
    ) -> float:
        """Sidereal longitude of the ascendant (Lagna) for a place (east longitude positive)."""
        ...

    def angles(
        self, jd_ut: float, latitude: float, longitude: float, profile: CalculationProfile
    ) -> Angles:
        """Sidereal ascendant and midheaven (MC, the culminating point of the ecliptic)."""
        ...

    def next_sunrise(
        self, jd_ut: float, latitude: float, longitude: float, profile: CalculationProfile
    ) -> float:
        """Julian Day (UT) of the first sunrise after ``jd_ut``, per ``profile.sunrise``."""
        ...

    def next_sunset(
        self, jd_ut: float, latitude: float, longitude: float, profile: CalculationProfile
    ) -> float:
        """Julian Day (UT) of the first sunset after ``jd_ut``, per ``profile.sunrise``."""
        ...


class TropicalEphemeris(Protocol):
    def tropical_positions(self, jd_ut: float) -> dict[WesternBody, BodyPosition]:
        """Tropical, apparent geocentric positions (true equinox of date) of the ten Western
        bodies. ``longitude`` here is tropical, not sidereal."""
        ...
