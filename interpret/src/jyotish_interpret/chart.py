"""ChartView: what rules evaluate. Derived only from longitudes, with the engine's own functions.

Real orders build it from :class:`~jyotish_engine.facts.ChartFacts`; example charts are written as
``"Cancer 12"`` (sign and degrees) and need no ephemeris. Both paths produce identical views.
Houses are whole-sign houses counted from any reference point (ADR-0013).
"""

import re
from collections.abc import Mapping
from functools import cached_property
from typing import Final

from pydantic import BaseModel, ConfigDict

from jyotish_engine.aspects import graha_aspected_signs
from jyotish_engine.combustion import is_combust
from jyotish_engine.dignity import PLANETS, Dignity, dignity, sign_lord
from jyotish_engine.domain import Graha, Rashi, deg_in_sign
from jyotish_engine.facts import ChartFacts
from jyotish_engine.nakshatra import Nakshatra, nakshatra_position
from jyotish_engine.varga import varga_sign

LAGNA: Final = "Lagna"
REFERENCES: Final = (LAGNA, *(g.value for g in Graha))
"""Points houses can be counted from."""

_POSITION = re.compile(r"^\s*([A-Za-z]+)\s+(\d{1,2}(?:\.\d+)?)\s*(R)?\s*$")


class Body(BaseModel):
    model_config = ConfigDict(frozen=True)

    longitude: float
    retrograde: bool = False

    @property
    def sign(self) -> Rashi:
        return Rashi.of(self.longitude)

    @property
    def degree(self) -> float:
        return deg_in_sign(self.longitude)


def parse_position(text: str) -> tuple[float, bool]:
    """``"Cancer 12"`` -> (102.0, False); ``"Libra 21.5 R"`` -> (201.5, True)."""
    match = _POSITION.match(text)
    if not match:
        raise ValueError(f"position must look like 'Cancer 12' or 'Libra 21.5 R', got {text!r}")
    sign, degree, retro = match.groups()
    deg = float(degree)
    if not 0 <= deg < 30:
        raise ValueError(f"degrees within a sign must be 0-30, got {deg}")
    return 30 * int(Rashi.from_name(sign)) + deg, retro is not None


class ChartView(BaseModel):
    model_config = ConfigDict(frozen=True)

    lagna: float
    bodies: dict[Graha, Body]

    # ----------------------------------------------------------------- construction

    @classmethod
    def from_longitudes(
        cls, lagna: float, bodies: Mapping[Graha, tuple[float, bool]]
    ) -> "ChartView":
        missing = [g.value for g in Graha if g not in bodies and g is not Graha.KETU]
        if missing:
            raise ValueError(f"chart needs positions for {missing}")
        result = {
            g: Body(longitude=lon % 360, retrograde=retro) for g, (lon, retro) in bodies.items()
        }
        if Graha.KETU not in result:  # Ketu is always opposite Rahu
            rahu = result[Graha.RAHU]
            result[Graha.KETU] = Body(longitude=(rahu.longitude + 180) % 360, retrograde=True)
        return cls(lagna=lagna % 360, bodies=result)

    @classmethod
    def from_positions(cls, lagna: str, planets: Mapping[str, str]) -> "ChartView":
        """From example-chart text: lagna "Aries 10", planets {"Saturn": "Libra 3 R", ...}."""
        lagna_lon, _ = parse_position(lagna)
        bodies = {Graha(name): parse_position(text) for name, text in planets.items()}
        return cls.from_longitudes(lagna_lon, bodies)

    @classmethod
    def from_facts(cls, facts: ChartFacts) -> "ChartView":
        rows = facts.planet_table.planets
        return cls.from_longitudes(
            facts.angles.ascendant, {g: (row.longitude, row.retrograde) for g, row in rows.items()}
        )

    # ----------------------------------------------------------------- queries

    def sign_of(self, point: str) -> Rashi:
        return Rashi.of(self.lagna) if point == LAGNA else self.bodies[Graha(point)].sign

    def house_of(self, point: str, *, counted_from: str = LAGNA) -> int:
        """Whole-sign house of ``point`` counted from ``counted_from`` (which is house 1)."""
        return (self.sign_of(point) - self.sign_of(counted_from)) % 12 + 1

    def nakshatra_of(self, point: str) -> Nakshatra:
        longitude = self.lagna if point == LAGNA else self.bodies[Graha(point)].longitude
        return nakshatra_position(longitude).nakshatra

    def sign_of_house(self, house: int, *, counted_from: str = LAGNA) -> Rashi:
        return Rashi((self.sign_of(counted_from) + house - 1) % 12)

    def lord_of_house(self, house: int, *, counted_from: str = LAGNA) -> Graha:
        return sign_lord(self.sign_of_house(house, counted_from=counted_from))

    def occupants(self, house: int, *, counted_from: str = LAGNA) -> tuple[Graha, ...]:
        sign = self.sign_of_house(house, counted_from=counted_from)
        return tuple(g for g in Graha if self.bodies[g].sign is sign)

    @cached_property
    def _signs(self) -> dict[Graha, Rashi]:
        return {g: b.sign for g, b in self.bodies.items()}

    def dignity_of(self, planet: Graha) -> Dignity | None:
        """None for Rahu and Ketu (no agreed dignities)."""
        if planet not in PLANETS:
            return None
        return dignity(planet, self.bodies[planet].longitude, self._signs)

    def is_combust(self, planet: Graha) -> bool:
        body = self.bodies[planet]
        return is_combust(
            planet, body.longitude, self.bodies[Graha.SUN].longitude, retrograde=body.retrograde
        )

    def varga_sign(self, planet: Graha, division: int) -> Rashi:
        """Sign in divisional chart D``division`` (Parashara rules; D9 is the same everywhere)."""
        return varga_sign(self.bodies[planet].longitude, division)

    def lords_of(self, planet: Graha, *, counted_from: str = LAGNA) -> tuple[int, ...]:
        """Houses (from a point) whose sign ``planet`` rules; empty for Rahu and Ketu."""
        return tuple(
            h for h in range(1, 13) if self.lord_of_house(h, counted_from=counted_from) is planet
        )

    def aspects(self, planet: Graha, target_sign: Rashi) -> bool:
        """Graha drishti of ``planet`` on a sign (nodes have none, see the engine)."""
        if planet not in PLANETS:
            return False
        return target_sign in graha_aspected_signs(planet, self.bodies[planet].sign)
