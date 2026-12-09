"""Aspects (drishti), whole-sign.

*Graha drishti* (planetary aspect): a planet aspects certain houses counted from its own sign, and
every planet there (``data/aspects.yaml``). Planets in the same sign are conjunct, not aspecting.

*Rashi drishti* (sign aspect, BPHS and Jaimini): a movable sign aspects the three fixed signs
except the one next to it, a fixed sign the three movable signs except the one next to it, and a
dual sign the other three dual signs. A planet aspects whatever its sign aspects; this applies to
all nine grahas, the nodes included. Sign aspects are always mutual.
"""

from collections.abc import Mapping
from typing import Final

from jyotish_engine.classical import ASHTAKAVARGA_PLANETS, aspect_table
from jyotish_engine.domain import Graha, Rashi

ASPECTING_PLANETS: Final = ASHTAKAVARGA_PLANETS
"""Planets with graha drishti here (the nodes are disputed and left out)."""

__all__ = [
    "ASPECTING_PLANETS",
    "aspect_houses",
    "graha_aspected_signs",
    "graha_aspects",
    "rashi_aspected_signs",
    "rashi_aspects",
]


def aspect_houses(planet: Graha) -> tuple[int, ...]:
    if planet not in ASPECTING_PLANETS:
        raise ValueError(f"{planet}: graha drishti is defined for Sun..Saturn, not the nodes")
    return aspect_table().houses[planet]


def graha_aspected_signs(planet: Graha, sign: Rashi) -> tuple[Rashi, ...]:
    """Signs aspected by ``planet`` standing in ``sign``, in house order."""
    return tuple(Rashi((sign + house - 1) % 12) for house in aspect_houses(planet))


def graha_aspects(signs: Mapping[Graha, Rashi]) -> dict[Graha, tuple[Graha, ...]]:
    """For each aspecting planet in ``signs``: the planets it aspects (in Graha order)."""
    return {
        planet: tuple(
            other
            for other in Graha
            if other in signs and signs[other] in graha_aspected_signs(planet, sign)
        )
        for planet, sign in signs.items()
        if planet in ASPECTING_PLANETS
    }


def rashi_aspected_signs(sign: Rashi) -> tuple[Rashi, ...]:
    """Signs aspected by ``sign`` (rashi drishti), in zodiac order."""
    modality = sign % 3  # 0 movable, 1 fixed, 2 dual
    target = {0: 1, 1: 0, 2: 2}[modality]
    return tuple(
        other for other in Rashi if other % 3 == target and (other - sign) % 12 not in (0, 1, 11)
    )


def rashi_aspects(signs: Mapping[Graha, Rashi]) -> dict[Graha, tuple[Graha, ...]]:
    """For each graha in ``signs`` (nodes included): the grahas it aspects by sign."""
    return {
        planet: tuple(
            other
            for other in Graha
            if other in signs and signs[other] in rashi_aspected_signs(sign)
        )
        for planet, sign in signs.items()
    }
