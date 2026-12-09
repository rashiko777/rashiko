"""Charts read from another reference point: Chandra lagna (Moon) and Surya lagna (Sun).

The reference's sign becomes house 1 and every body's house is counted from it in whole signs,
exactly like the rasi chart is counted from the Lagna.
"""

from collections.abc import Mapping

from pydantic import BaseModel, ConfigDict

from jyotish_engine.domain import Graha, Rashi

__all__ = ["ReferenceChart", "build_reference_chart", "chandra_lagna", "house_from", "surya_lagna"]


def house_from(sign: Rashi, reference: Rashi) -> int:
    """House (1-12) of ``sign`` counted from ``reference`` (the reference itself is house 1)."""
    return (sign - reference) % 12 + 1


class ReferenceChart(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    reference: str
    """What house 1 is counted from, e.g. "Moon"."""
    first_house: Rashi
    houses: dict[str, int]
    """Body ("Sun".."Ketu", "Lagna") -> house from the reference."""

    def occupants(self, house: int) -> tuple[str, ...]:
        return tuple(body for body, h in self.houses.items() if h == house)


def build_reference_chart(reference: str, signs: Mapping[str, Rashi]) -> ReferenceChart:
    if reference not in signs:
        raise ValueError(f"the sign of the reference {reference!r} is needed")
    first = signs[reference]
    return ReferenceChart(
        reference=reference,
        first_house=first,
        houses={body: house_from(sign, first) for body, sign in signs.items()},
    )


def chandra_lagna(signs: Mapping[str, Rashi]) -> ReferenceChart:
    return build_reference_chart(Graha.MOON.value, signs)


def surya_lagna(signs: Mapping[str, Rashi]) -> ReferenceChart:
    return build_reference_chart(Graha.SUN.value, signs)
