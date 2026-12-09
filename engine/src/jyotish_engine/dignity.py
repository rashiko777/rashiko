"""Planetary dignity (how well a planet is placed in its sign) and planetary relationships.

A planet is, in order of precedence: *exalted* (in its exaltation zone), in *moolatrikona*, in its
*own* sign, *debilitated* (in the sign opposite exaltation), or else placed in a sign whose lord
is its great friend / friend / neutral / enemy / great enemy. That last relationship is the
*compound* one: the planet's natural view of the lord combined with their temporary relationship
in this chart (lord 2nd-4th or 10th-12th from the planet = temporary friend).

Only Sun..Saturn have dignities here; the nodes' dignities are disputed between texts. Data and
citations: ``data/dignity.yaml``.
"""

from collections.abc import Mapping
from enum import StrEnum
from fractions import Fraction
from functools import cache
from typing import Final

from jyotish_engine.classical import ASHTAKAVARGA_PLANETS, dignity_table
from jyotish_engine.domain import Graha, Rashi

PLANETS: Final = ASHTAKAVARGA_PLANETS
"""The seven planets that have dignities."""

__all__ = [
    "PLANETS",
    "Dignity",
    "Relationship",
    "compound_relationship",
    "debilitation_sign",
    "dignity",
    "natural_relationship",
    "sign_lord",
    "temporal_relationship",
]


class Relationship(StrEnum):
    GREAT_FRIEND = "great friend"
    FRIEND = "friend"
    NEUTRAL = "neutral"
    ENEMY = "enemy"
    GREAT_ENEMY = "great enemy"


class Dignity(StrEnum):
    EXALTED = "exalted"
    MOOLATRIKONA = "moolatrikona"
    OWN = "own"
    GREAT_FRIEND = "great friend"
    FRIEND = "friend"
    NEUTRAL = "neutral"
    ENEMY = "enemy"
    GREAT_ENEMY = "great enemy"
    DEBILITATED = "debilitated"

    @classmethod
    def from_name(cls, name: str) -> "Dignity":
        """Look up by name or a common alias (any case), e.g. "Friendly", "Adhi Mitra", "Exalt."."""
        key = " ".join(name.replace("_", " ").replace(".", " ").split()).casefold()
        for dignity in cls:
            if key == dignity.value or key in _DIGNITY_ALIASES.get(dignity, ()):
                return dignity
        raise ValueError(f"Unknown dignity: {name!r}")


_DIGNITY_ALIASES: Final[dict[Dignity, tuple[str, ...]]] = {
    Dignity.EXALTED: ("exalt", "exaltation", "uchcha"),
    Dignity.MOOLATRIKONA: ("mooltrikona", "mulatrikona", "moola trikona", "mt"),
    Dignity.OWN: ("own sign", "own house", "swakshetra", "swa"),
    Dignity.GREAT_FRIEND: ("adhi mitra", "adhimitra", "best friend"),
    Dignity.FRIEND: ("friendly", "mitra"),
    Dignity.NEUTRAL: ("sama",),
    Dignity.ENEMY: ("inimical", "shatru"),
    Dignity.GREAT_ENEMY: ("adhi shatru", "adhishatru", "bitter enemy"),
    Dignity.DEBILITATED: ("debilitation", "debil", "neecha"),
}

R = Relationship
_COMPOUND: Final = {
    (R.FRIEND, R.FRIEND): R.GREAT_FRIEND,
    (R.NEUTRAL, R.FRIEND): R.FRIEND,
    (R.ENEMY, R.FRIEND): R.NEUTRAL,
    (R.FRIEND, R.ENEMY): R.NEUTRAL,
    (R.NEUTRAL, R.ENEMY): R.ENEMY,
    (R.ENEMY, R.ENEMY): R.GREAT_ENEMY,
}
"""(natural, temporary) -> compound relationship."""


@cache
def _sign_lords() -> dict[Rashi, Graha]:
    return {sign: planet for planet, signs in dignity_table().own_signs.items() for sign in signs}


def sign_lord(sign: Rashi) -> Graha:
    return _sign_lords()[sign]


def _require_planet(planet: Graha) -> None:
    if planet not in PLANETS:
        raise ValueError(f"{planet}: dignities are defined for Sun..Saturn, not the lunar nodes")


def debilitation_sign(planet: Graha) -> Rashi:
    _require_planet(planet)
    return Rashi((dignity_table().exaltation[planet].sign + 6) % 12)


def natural_relationship(planet: Graha, other: Graha) -> Relationship:
    """How ``planet`` naturally regards ``other`` (friend, neutral or enemy)."""
    _require_planet(planet)
    rel = dignity_table().natural_relationships[planet]
    if other in rel.friends:
        return R.FRIEND
    if other in rel.enemies:
        return R.ENEMY
    if other in rel.neutral:
        return R.NEUTRAL
    raise ValueError(f"No natural relationship from {planet} to {other}")


def temporal_relationship(planet_sign: Rashi, other_sign: Rashi) -> Relationship:
    """Temporary friend or enemy: the house of ``other_sign`` counted from ``planet_sign``."""
    house = (other_sign - planet_sign) % 12 + 1
    return R.FRIEND if house in dignity_table().temporal_friend_houses else R.ENEMY


def compound_relationship(
    planet: Graha, other: Graha, signs: Mapping[Graha, Rashi]
) -> Relationship:
    """Natural and temporary relationship combined (the five-fold *panchadha maitri*)."""
    missing = [g.value for g in (planet, other) if g not in signs]
    if missing:
        raise ValueError(f"Compound relationship needs the signs of {missing}")
    natural = natural_relationship(planet, other)
    temporal = temporal_relationship(signs[planet], signs[other])
    return _COMPOUND[natural, temporal]


def dignity(planet: Graha, longitude: float, signs: Mapping[Graha, Rashi]) -> Dignity:
    """Dignity of ``planet`` at sidereal ``longitude``; ``signs`` gives the other planets' signs."""
    _require_planet(planet)
    table = dignity_table()
    exact = Fraction(longitude) % 360
    sign = Rashi(int(exact // 30))
    deg = exact - 30 * sign

    exaltation = table.exaltation[planet]
    if sign is exaltation.sign and deg < Fraction(exaltation.until):
        return Dignity.EXALTED
    zone = table.moolatrikona[planet]
    if sign is zone.sign and Fraction(zone.start) <= deg < Fraction(zone.end):
        return Dignity.MOOLATRIKONA
    lord = sign_lord(sign)
    if lord is planet:
        return Dignity.OWN
    if sign is debilitation_sign(planet):
        return Dignity.DEBILITATED
    return Dignity(compound_relationship(planet, lord, {**signs, planet: sign}).value)
