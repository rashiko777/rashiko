"""Vimshottari dasha: the 120-year cycle of nine planetary periods.

The first maha dasha is ruled by the lord of the Moon's nakshatra at birth; the unelapsed fraction
of that nakshatra is the unelapsed fraction of the first period (the *balance*). Each period divides
into nine sub-periods in the same order, starting from its own lord, in proportion to their years
(maha → antar → pratyantar → sookshma → prana).

Periods are computed in *dasha years from birth*, then converted to Julian Days by a timescale
chosen by the profile (:class:`jyotish_engine.profile.DashaYear`): fixed-length years, or "solar"
years measured by the Sun's actual sidereal motion (Jagannatha Hora).
"""

import datetime as dt
import math
from dataclasses import dataclass, field
from typing import Final, Protocol

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import utc_from_julian_day
from jyotish_engine.classical import vimshottari_table
from jyotish_engine.domain import Graha
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.nakshatra import nakshatra_position
from jyotish_engine.profile import CalculationProfile, DashaYear

MAX_DEPTH: Final = 5  # maha, antar, pratyantar, sookshma, prana
_FIXED_YEAR_DAYS: Final[dict[DashaYear, float]] = {
    DashaYear.SIDEREAL: 365.256363004,
    DashaYear.TROPICAL: 365.24219,
    DashaYear.JULIAN: 365.25,
    DashaYear.SAVANA: 360.0,
}
_SIDEREAL_YEAR_DAYS: Final = 365.256363004


class DashaOutOfRangeError(ValueError):
    """The requested date is outside the computed 120-year cycle."""


# --------------------------------------------------------------------------- timescales


class DashaTimescale(Protocol):
    def jd(self, years: float) -> float:
        """Julian Day (UT) that is ``years`` dasha years after birth (negative = before)."""
        ...


@dataclass(frozen=True)
class UniformYears:
    birth_jd: float
    days_per_year: float

    def jd(self, years: float) -> float:
        return self.birth_jd + years * self.days_per_year


@dataclass
class SolarYears:
    """One dasha year = one sidereal revolution of the Sun; fractions follow the Sun's motion.

    ``jd(y)`` is the moment the Sun has moved ``y * 360°`` (sidereal) from its birth position.
    The Sun never moves backward, so the solution is unique; it is found by Newton iteration.
    """

    birth_jd: float
    ephemeris: Ephemeris
    profile: CalculationProfile
    _cache: dict[float, float] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self) -> None:
        self._sun0 = self.ephemeris.position(self.birth_jd, Graha.SUN, self.profile).longitude

    def jd(self, years: float) -> float:
        if years in self._cache:
            return self._cache[years]
        target = self._sun0 + years * 360.0
        jd = self.birth_jd + years * _SIDEREAL_YEAR_DAYS  # within a few days of the answer
        for _ in range(50):
            sun = self.ephemeris.position(jd, Graha.SUN, self.profile)
            error = math.remainder(target - sun.longitude, 360.0)  # wrapped to ±180°
            jd += error / sun.speed
            if abs(error) < 1e-9:
                break
        else:  # pragma: no cover — the Sun's motion is smooth; never observed
            raise RuntimeError(f"Solar dasha year did not converge for {years} years")
        self._cache[years] = jd
        return jd


def dasha_timescale(
    birth_jd: float, ephemeris: Ephemeris, profile: CalculationProfile
) -> DashaTimescale:
    if profile.dasha_year is DashaYear.SOLAR:
        return SolarYears(birth_jd, ephemeris, profile)
    return UniformYears(birth_jd, _FIXED_YEAR_DAYS[profile.dasha_year])


# --------------------------------------------------------------------------- periods


class DashaPeriod(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    path: tuple[Graha, ...]
    """Lords from maha down to this level, e.g. (Ketu, Venus) for Ketu-Venus antar dasha."""
    start_years: float
    end_years: float
    """Dasha years from birth (negative = before birth)."""
    start_jd: float
    end_jd: float

    @property
    def lord(self) -> Graha:
        return self.path[-1]

    @property
    def level(self) -> int:
        """1 = maha, 2 = antar, 3 = pratyantar, 4 = sookshma, 5 = prana."""
        return len(self.path)

    @property
    def start(self) -> dt.datetime:
        return utc_from_julian_day(self.start_jd)

    @property
    def end(self) -> dt.datetime:
        return utc_from_julian_day(self.end_jd)


def _cycle_from(lord: Graha) -> list[tuple[Graha, int]]:
    order = [(p.lord, p.years) for p in vimshottari_table().periods]
    start = next(i for i, (g, _) in enumerate(order) if g is lord)
    return order[start:] + order[:start]


@dataclass(frozen=True)
class VimshottariDasha:
    balance_lord: Graha
    balance_years: float
    """Years of the first maha dasha remaining at birth."""
    mahadashas: tuple[DashaPeriod, ...]
    timescale: DashaTimescale

    def _period(self, path: tuple[Graha, ...], start: float, end: float) -> DashaPeriod:
        return DashaPeriod(
            path=path,
            start_years=start,
            end_years=end,
            start_jd=self.timescale.jd(start),
            end_jd=self.timescale.jd(end),
        )

    def subperiods(self, period: DashaPeriod) -> tuple[DashaPeriod, ...]:
        """The nine sub-periods of ``period``, starting with its own lord."""
        if period.level >= MAX_DEPTH:
            raise ValueError(f"No sub-periods below level {MAX_DEPTH} (prana)")
        total = vimshottari_table().total_years
        length = period.end_years - period.start_years
        result = []
        start = period.start_years
        cycle = _cycle_from(period.lord)
        for index, (lord, years) in enumerate(cycle):
            # Last child ends exactly where the parent ends: no floating-point drift or gaps.
            end = period.end_years if index == len(cycle) - 1 else start + length * years / total
            result.append(self._period((*period.path, lord), start, end))
            start = end
        return tuple(result)

    def active(self, jd_ut: float, depth: int = 3) -> list[DashaPeriod]:
        """Running periods at ``jd_ut``, from maha down to ``depth`` levels."""
        if not 1 <= depth <= MAX_DEPTH:
            raise ValueError(f"depth must be 1-{MAX_DEPTH}, got {depth}")
        path: list[DashaPeriod] = []
        candidates: tuple[DashaPeriod, ...] = self.mahadashas
        for _ in range(depth):
            current = next((p for p in candidates if p.start_jd <= jd_ut < p.end_jd), None)
            if current is None:
                raise DashaOutOfRangeError(f"JD {jd_ut} is outside this Vimshottari cycle")
            path.append(current)
            if len(path) < depth:
                candidates = self.subperiods(current)
        return path


def build_vimshottari(
    moon_longitude: float, timescale: DashaTimescale, *, cycle: int = 0
) -> VimshottariDasha:
    """Vimshottari dasha from the natal Moon's sidereal longitude.

    ``cycle`` selects which 120-year cycle to list (0 = the one containing birth).
    """
    nak = nakshatra_position(moon_longitude)
    lord = nak.nakshatra.lord
    order = _cycle_from(lord)
    first_years = order[0][1]
    balance = first_years * nak.fraction_left

    dasha = VimshottariDasha(
        balance_lord=lord, balance_years=balance, mahadashas=(), timescale=timescale
    )
    start = balance - first_years + cycle * vimshottari_table().total_years
    mahas = []
    for maha_lord, years in order:
        mahas.append(dasha._period((maha_lord,), start, start + years))
        start += years
    return VimshottariDasha(
        balance_lord=lord, balance_years=balance, mahadashas=tuple(mahas), timescale=timescale
    )
