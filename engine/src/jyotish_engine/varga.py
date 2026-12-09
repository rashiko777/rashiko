"""Divisional charts (vargas): each sign is split into N parts, each part mapped to a sign.

Rules follow Brihat Parashara Hora Shastra (varga chapter) unless a profile selects another
:class:`~jyotish_engine.profile.VargaMethod`. All divisions were checked against a Jagannatha Hora
printout (D2-D60). Division boundaries are decided with exact rational arithmetic.

Terms: a sign is *odd* (Aries, Gemini, …) or *even* (Taurus, Cancer, …), and *movable* (Aries,
Cancer, Libra, Capricorn), *fixed* (Taurus, Leo, Scorpio, Aquarius) or *dual* (the rest).
"""

import math
from collections.abc import Callable
from fractions import Fraction
from typing import Final

from jyotish_engine.domain import VARGA_DIVISIONS, Rashi, normalize_degrees
from jyotish_engine.profile import VargaMethod

SUPPORTED_DIVISIONS: Final = VARGA_DIVISIONS


def _is_odd(sign: int) -> bool:
    return sign % 2 == 0  # Aries (index 0) is the first, odd, sign


def _modality(sign: int) -> int:
    """0 = movable, 1 = fixed, 2 = dual."""
    return sign % 3


def _from(start: int, part: int) -> int:
    return (start + part) % 12


# Each rule: (sign index, part index within sign, degrees within sign) -> varga sign index
Rule = Callable[[int, int, Fraction], int]


def _by_parity(odd_start: int | None, even_start: int | None) -> Rule:
    """Count from a fixed sign (or the sign itself / an offset from it when given as None)."""

    def rule(sign: int, part: int, _deg: Fraction) -> int:
        start = odd_start if _is_odd(sign) else even_start
        return _from(sign if start is None else start, part)

    return rule


def _by_offset(odd_offset: int, even_offset: int) -> Rule:
    """Count from the sign itself plus an offset (e.g. even signs from the 7th = offset 6)."""

    def rule(sign: int, part: int, _deg: Fraction) -> int:
        return _from(sign + (odd_offset if _is_odd(sign) else even_offset), part)

    return rule


def _by_modality(movable: int, fixed: int, dual: int) -> Rule:
    def rule(sign: int, part: int, _deg: Fraction) -> int:
        return _from((movable, fixed, dual)[_modality(sign)], part)

    return rule


def _hora(sign: int, part: int, _deg: Fraction) -> int:
    leo, cancer = Rashi.LEO, Rashi.CANCER
    first, second = (leo, cancer) if _is_odd(sign) else (cancer, leo)
    return first if part == 0 else second


def _drekkana(sign: int, part: int, _deg: Fraction) -> int:
    return _from(sign, 4 * part)  # same sign, 5th, 9th


def _chaturthamsa(sign: int, part: int, _deg: Fraction) -> int:
    return _from(sign, 3 * part)  # same sign, 4th, 7th, 10th


_PANCHAMSA_ODD = (Rashi.ARIES, Rashi.AQUARIUS, Rashi.SAGITTARIUS, Rashi.GEMINI, Rashi.LIBRA)
_PANCHAMSA_EVEN = (Rashi.TAURUS, Rashi.VIRGO, Rashi.PISCES, Rashi.CAPRICORN, Rashi.SCORPIO)


def _panchamsa(sign: int, part: int, _deg: Fraction) -> int:
    return (_PANCHAMSA_ODD if _is_odd(sign) else _PANCHAMSA_EVEN)[part]


# Trimsamsa: unequal parts (upper bound in degrees, sign)
_TRIMSAMSA_ODD = ((5, Rashi.ARIES), (10, Rashi.AQUARIUS), (18, Rashi.SAGITTARIUS),
                  (25, Rashi.GEMINI), (30, Rashi.LIBRA))  # fmt: skip
_TRIMSAMSA_EVEN = ((5, Rashi.TAURUS), (12, Rashi.VIRGO), (20, Rashi.PISCES),
                   (25, Rashi.CAPRICORN), (30, Rashi.SCORPIO))  # fmt: skip


def _trimsamsa(sign: int, _part: int, deg: Fraction) -> int:
    for upper, varga in _TRIMSAMSA_ODD if _is_odd(sign) else _TRIMSAMSA_EVEN:
        if deg < upper:
            return varga
    raise AssertionError("degrees within sign must be < 30")  # pragma: no cover


def _continuous(division: int) -> Rule:
    """Parts counted continuously through the zodiac from Aries (parivritti)."""

    def rule(sign: int, part: int, _deg: Fraction) -> int:
        return (sign * division + part) % 12

    return rule


_PARASHARA: Final[dict[int, Rule]] = {
    1: lambda sign, _part, _deg: sign,
    2: _hora,
    3: _drekkana,
    4: _chaturthamsa,
    5: _panchamsa,
    6: _by_parity(Rashi.ARIES, Rashi.LIBRA),
    7: _by_offset(0, 6),
    8: _by_modality(Rashi.ARIES, Rashi.SAGITTARIUS, Rashi.LEO),
    9: _continuous(9),  # = movable from itself, fixed from 9th, dual from 5th
    10: _by_offset(0, 8),
    11: _continuous(11),  # matches Jagannatha Hora "D-11"
    12: _by_offset(0, 0),
    16: _by_modality(Rashi.ARIES, Rashi.LEO, Rashi.SAGITTARIUS),
    20: _by_modality(Rashi.ARIES, Rashi.SAGITTARIUS, Rashi.LEO),
    24: _by_parity(Rashi.LEO, Rashi.CANCER),
    27: _continuous(27),  # = fire from Ar, earth from Cn, air from Li, water from Cp
    30: _trimsamsa,
    40: _by_parity(Rashi.ARIES, Rashi.LIBRA),
    45: _by_modality(Rashi.ARIES, Rashi.LEO, Rashi.SAGITTARIUS),
    60: _by_offset(0, 0),
}


def varga_sign(
    longitude: float, division: int, method: VargaMethod = VargaMethod.PARASHARA
) -> Rashi:
    """Sign occupied in divisional chart D``division`` by a sidereal ``longitude``."""
    if division not in _PARASHARA:
        raise ValueError(f"Unsupported division D{division}; supported: {SUPPORTED_DIVISIONS}")

    exact = Fraction(normalize_degrees(longitude))
    sign = math.floor(exact / 30) % 12
    deg = exact - 30 * sign
    part = min(division - 1, math.floor(deg * division / 30))

    if method is VargaMethod.CYCLIC:
        return Rashi(_continuous(division)(sign, part, deg))
    if method is VargaMethod.UMA_SHAMBHU_HORA:
        if division != 2:
            raise ValueError(f"{method.value} applies only to D2, not D{division}")
        return Rashi((2 * sign + (part if _is_odd(sign) else 1 - part)) % 12)
    return Rashi(_PARASHARA[division](sign, part, deg))


def is_vargottama(longitude: float, method: VargaMethod = VargaMethod.PARASHARA) -> bool:
    """Same sign in the rashi chart (D1) and the navamsa (D9)."""
    return varga_sign(longitude, 9, method) is Rashi.of(longitude)
