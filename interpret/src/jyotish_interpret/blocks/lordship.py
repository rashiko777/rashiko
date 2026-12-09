"""Blocks about house lords: where they sit, how they relate, which houses a planet rules."""

from itertools import product
from typing import Annotated, Literal

from pydantic import Field

from jyotish_engine.classical import dignity_table
from jyotish_engine.dignity import debilitation_sign, sign_lord
from jyotish_engine.domain import Graha, Rashi
from jyotish_interpret.blocks.base import (
    Block,
    House,
    Reference,
    Result,
    Sign,
    from_text,
    ordinal,
    register,
)
from jyotish_interpret.chart import ChartView

Houses = Annotated[tuple[House, ...], Field(min_length=1)]
Relation = Literal["conjunct", "mutual_aspect", "exchange"]


@register(
    "house_lord_in_house",
    "The lord of a house sits in one of the given houses (both counted from the same point).",
)
class HouseLordInHouse(Block):
    house: House
    counted_from: Reference = Field(default="Lagna", alias="from")
    houses: Houses

    def check(self, chart: ChartView) -> Result:
        lord = chart.lord_of_house(self.house, counted_from=self.counted_from)
        placed = chart.house_of(lord.value, counted_from=self.counted_from)
        return Result(
            holds=placed in self.houses,
            evidence=(
                f"{lord.value}, lord of the {ordinal(self.house)} house from "
                f"{from_text(self.counted_from)}, is in the {ordinal(placed)}",
            ),
        )


def _related(chart: ChartView, a: Graha, b: Graha, relations: tuple[Relation, ...]) -> str | None:
    sa, sb = chart.bodies[a].sign, chart.bodies[b].sign
    if "conjunct" in relations and sa is sb:
        return f"{a.value} and {b.value} are together in {sa.english}"
    if "mutual_aspect" in relations and chart.aspects(a, sb) and chart.aspects(b, sa):
        return f"{a.value} and {b.value} aspect each other"
    if "exchange" in relations and sign_lord(sa) is b and sign_lord(sb) is a:
        return f"{a.value} and {b.value} exchange signs ({sa.english} and {sb.english})"
    return None


@register(
    "house_lords_related", "A lord of one group of houses is linked with a lord of another group."
)
class HouseLordsRelated(Block):
    houses_a: Houses
    houses_b: Houses
    counted_from: Reference = Field(default="Lagna", alias="from")
    relations: Annotated[tuple[Relation, ...], Field(min_length=1)] = (
        "conjunct",
        "mutual_aspect",
        "exchange",
    )
    distinct: bool = True
    """Require two different planets (one planet ruling both groups is a separate rule)."""

    def check(self, chart: ChartView) -> Result:
        found = []
        for ha, hb in product(self.houses_a, self.houses_b):
            a = chart.lord_of_house(ha, counted_from=self.counted_from)
            b = chart.lord_of_house(hb, counted_from=self.counted_from)
            if a is b:
                if not self.distinct:
                    found.append(f"{a.value} rules both the {ordinal(ha)} and the {ordinal(hb)}")
                continue
            link = _related(chart, a, b, self.relations)
            if link:
                found.append(f"{link}: lords of the {ordinal(ha)} and the {ordinal(hb)}")
        unique = tuple(dict.fromkeys(found))
        if unique:
            return Result(holds=True, evidence=unique)
        return Result(holds=False, evidence=("no such link between the lords",))


@register("planet_rules_houses", "A planet rules at least one house from each of the given groups.")
class PlanetRulesHouses(Block):
    planet: Graha
    counted_from: Reference = Field(default="Lagna", alias="from")
    groups: Annotated[tuple[Houses, ...], Field(min_length=1)]

    def check(self, chart: ChartView) -> Result:
        ruled = chart.lords_of(self.planet, counted_from=self.counted_from)
        holds = all(set(group) & set(ruled) for group in self.groups)
        houses = " and ".join(ordinal(h) for h in ruled) or "no houses"
        return Result(
            holds=holds,
            evidence=(
                f"{self.planet.value} rules the {houses} from {from_text(self.counted_from)}",
            ),
        )


def _related_sign(planet: Graha, which: str, chart: ChartView) -> Rashi:
    if which == "occupied":
        return chart.bodies[planet].sign
    if which == "exaltation":
        return dignity_table().exaltation[planet].sign
    return debilitation_sign(planet)


@register(
    "planet_lord_in_house",
    "The lord of a sign linked to a planet (the sign it occupies, or its exaltation or "
    "debilitation sign) sits in the given houses.",
)
class PlanetLordInHouse(Block):
    planet: Graha
    sign_of: Literal["occupied", "exaltation", "debilitation"] = "occupied"
    counted_from: Reference = Field(default="Lagna", alias="from")
    houses: Houses

    def check(self, chart: ChartView) -> Result:
        if self.sign_of != "occupied" and self.planet in (Graha.RAHU, Graha.KETU):
            return Result(
                holds=False, evidence=(f"{self.planet.value} has no agreed {self.sign_of} sign",)
            )
        sign = _related_sign(self.planet, self.sign_of, chart)
        lord = sign_lord(sign)
        placed = chart.house_of(lord.value, counted_from=self.counted_from)
        label = {
            "occupied": f"the sign {self.planet.value} occupies",
            "exaltation": f"{self.planet.value}'s exaltation sign",
            "debilitation": f"{self.planet.value}'s debilitation sign",
        }[self.sign_of]
        return Result(
            holds=placed in self.houses,
            evidence=(
                f"{lord.value}, lord of {label} ({sign.english}), is in the {ordinal(placed)} "
                f"house from {from_text(self.counted_from)}",
            ),
        )


@register(
    "planet_varga_sign", "A planet is in one of the given signs in a divisional chart (e.g. D9)."
)
class PlanetVargaSign(Block):
    planet: Graha
    division: int = Field(ge=1, le=60)
    signs: Annotated[tuple[Sign, ...], Field(min_length=1)]

    def check(self, chart: ChartView) -> Result:
        sign = chart.varga_sign(self.planet, self.division)
        return Result(
            holds=sign in self.signs,
            evidence=(f"{self.planet.value} is in {sign.english} in D{self.division}",),
        )
