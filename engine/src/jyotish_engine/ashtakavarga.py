"""Ashtakavarga: benefic points from eight reference points.

For each of the seven planets (Sun..Saturn), each reference point (the seven planets and the Lagna)
gives one bindu to certain houses counted from itself (classical table, see
``data/ashtakavarga.yaml``). The result is the planet's *Bhinnashtakavarga* (BAV): bindus in each of
the 12 signs. Summed over planets it is the *Sarvashtakavarga* (SAV), always 337 in total.

Only the rashi (sign) of each reference matters, not its degree.
"""

from collections.abc import Mapping

from pydantic import BaseModel, ConfigDict

from jyotish_engine.classical import (
    ASHTAKAVARGA_PLANETS,
    ASHTAKAVARGA_REFERENCES,
    ashtakavarga_table,
)
from jyotish_engine.domain import Graha, Rashi

REFERENCES = ASHTAKAVARGA_REFERENCES

__all__ = ["ASHTAKAVARGA_PLANETS", "REFERENCES", "Ashtakavarga", "build_ashtakavarga"]


class Ashtakavarga(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    bav: dict[Graha, list[int]]
    """Planet -> bindus per sign, index = Rashi (Aries = 0)."""
    sav: list[int]
    """Total bindus per sign."""


def build_ashtakavarga(signs: Mapping[str, Rashi]) -> Ashtakavarga:
    """Ashtakavarga from the signs of the reference points ("Sun".."Saturn", "Lagna")."""
    missing = [ref for ref in REFERENCES if ref not in signs]
    if missing:
        raise ValueError(f"Ashtakavarga needs the signs of {missing}")

    table = ashtakavarga_table()
    bav: dict[Graha, list[int]] = {}
    for planet in ASHTAKAVARGA_PLANETS:
        bindus = [0] * 12
        for ref, houses in table.tables[planet].items():
            for house in houses:
                bindus[(signs[ref] + house - 1) % 12] += 1
        bav[planet] = bindus
    sav = [sum(column) for column in zip(*bav.values(), strict=True)]
    return Ashtakavarga(bav=bav, sav=sav)
