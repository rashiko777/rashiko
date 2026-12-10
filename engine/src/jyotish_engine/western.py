"""Western (tropical) astrology calculations for the Sun sign horoscope: tropical signs, solar
houses, whole-sign aspects, the lunar phase and the exact times of the Moon's aspects.

Kept apart from the Vedic calculators: tropical longitudes come from
:meth:`TropicalEphemeris.tropical_positions` and no ayanamsa is involved
(docs/specs/daily-horoscope.md, section 4).
"""

from collections.abc import Callable
from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict

from jyotish_engine.domain import WesternBody, normalize_degrees
from jyotish_engine.ephemeris import TropicalEphemeris

ZODIAC: Final = (
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
)  # fmt: skip
"""The tropical signs, Aries (0°) first."""


class Aspect(StrEnum):
    CONJUNCTION = "conjunction"
    SEXTILE = "sextile"
    SQUARE = "square"
    TRINE = "trine"
    OPPOSITION = "opposition"

    @property
    def angle(self) -> float:
        return ASPECT_ANGLE[self]

    @property
    def verb(self) -> str:
        """e.g. "trines", for "Venus trines your sign"."""
        return ASPECT_VERB[self]


ASPECT_ANGLE: Final[dict[Aspect, float]] = {
    Aspect.CONJUNCTION: 0.0, Aspect.SEXTILE: 60.0, Aspect.SQUARE: 90.0,
    Aspect.TRINE: 120.0, Aspect.OPPOSITION: 180.0,
}  # fmt: skip
ASPECT_VERB: Final[dict[Aspect, str]] = {
    Aspect.CONJUNCTION: "joins", Aspect.SEXTILE: "sextiles", Aspect.SQUARE: "squares",
    Aspect.TRINE: "trines", Aspect.OPPOSITION: "opposes",
}  # fmt: skip
HARMONIOUS: Final = frozenset({Aspect.SEXTILE, Aspect.TRINE})
TENSE: Final = frozenset({Aspect.SQUARE, Aspect.OPPOSITION})

WHOLE_SIGN_ASPECT: Final[dict[int, Aspect]] = {
    1: Aspect.CONJUNCTION, 3: Aspect.SEXTILE, 11: Aspect.SEXTILE, 4: Aspect.SQUARE,
    10: Aspect.SQUARE, 5: Aspect.TRINE, 9: Aspect.TRINE, 7: Aspect.OPPOSITION,
}  # fmt: skip
"""Solar house → the aspect a planet there makes to the Sun sign (2, 6, 8, 12: none)."""

PHASES: Final = (
    "new moon", "waxing crescent", "first quarter", "waxing gibbous",
    "full moon", "waning gibbous", "last quarter", "waning crescent",
)  # fmt: skip


def sign_of(longitude: float) -> int:
    """Tropical sign index, 0 (Aries) to 11 (Pisces)."""
    return int(normalize_degrees(longitude) // 30) % 12


def solar_house(sign: int, sun_sign: int) -> int:
    """The house of ``sign`` counted from the Sun sign as the 1st (solar houses)."""
    return (sign - sun_sign) % 12 + 1


def whole_sign_aspect(house: int) -> Aspect | None:
    return WHOLE_SIGN_ASPECT.get(house)


def lunar_phase(sun: float, moon: float) -> int:
    """Index into :data:`PHASES`: eight 45° phases centred on new, crescent, quarter..."""
    elongation = normalize_degrees(moon - sun)
    return int(normalize_degrees(elongation + 22.5) // 45) % 8


def separation(a: float, b: float) -> float:
    """The smaller angle between two longitudes, [0, 180]."""
    d = normalize_degrees(a - b)
    return 360.0 - d if d > 180.0 else d


def aspect_within(a: float, b: float, orb: float) -> Aspect | None:
    """The major aspect between two longitudes within ``orb`` degrees, if any."""
    gap = separation(a, b)
    for aspect, angle in ASPECT_ANGLE.items():
        if abs(gap - angle) <= orb:
            return aspect
    return None


class ExactAspect(BaseModel):
    model_config = ConfigDict(frozen=True)

    body: WesternBody
    """The body the Moon aspects."""
    aspect: Aspect
    jd_ut: float


def _moon_aspects(
    longitudes: Callable[[float], dict[WesternBody, float]], start: float, end: float
) -> list[ExactAspect]:
    step = 1 / 24
    found: list[ExactAspect] = []
    targets = [b for b in WesternBody if b is not WesternBody.MOON]

    def offsets(jd: float) -> dict[tuple[WesternBody, Aspect, int], float]:
        """Signed distance of the elongation from each aspect angle (both sides of 60, 90, 120)."""
        lon = longitudes(jd)
        result: dict[tuple[WesternBody, Aspect, int], float] = {}
        for body in targets:
            elongation = normalize_degrees(lon[WesternBody.MOON] - lon[body])
            for aspect, angle in ASPECT_ANGLE.items():
                for side, exact in enumerate({angle, normalize_degrees(360.0 - angle)}):
                    d = normalize_degrees(elongation - exact + 180.0) - 180.0
                    result[(body, aspect, side)] = d
        return result

    jd, before = start, offsets(start)
    while jd < end:
        nxt = min(jd + step, end)
        after = offsets(nxt)
        for key, d0 in before.items():
            d1 = after[key]
            if d0 < 0 <= d1 and d1 - d0 < 30:  # the Moon is the fast body: crossing forwards
                lo, hi = jd, nxt
                while hi - lo > 1 / 1440:
                    mid = (lo + hi) / 2
                    if offsets(mid)[key] < 0:
                        lo = mid
                    else:
                        hi = mid
                found.append(ExactAspect(body=key[0], aspect=key[1], jd_ut=hi))
        jd, before = nxt, after
    return sorted(found, key=lambda a: a.jd_ut)


def moon_aspects(ephemeris: TropicalEphemeris, start: float, end: float) -> list[ExactAspect]:
    """Each moment between ``start`` and ``end`` (Julian Days, UT) when the Moon makes an exact
    major aspect to another body, sampled hourly and refined to the minute."""

    def longitudes(jd: float) -> dict[WesternBody, float]:
        return {b: p.longitude for b, p in ephemeris.tropical_positions(jd).items()}

    return _moon_aspects(longitudes, start, end)
