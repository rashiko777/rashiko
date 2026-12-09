"""Blocks about planets together: conjunction, aspects, condition, occupancy, the nodal axis."""

from typing import Annotated, Literal

from pydantic import Field

from jyotish_engine.domain import Graha
from jyotish_interpret.blocks.base import (
    Block,
    House,
    Reference,
    Result,
    from_text,
    ordinal,
    register,
)
from jyotish_interpret.chart import ChartView

Planets = Annotated[tuple[Graha, ...], Field(min_length=1)]


@register("planets_conjunct", "All the given planets are in the same sign.")
class PlanetsConjunct(Block):
    planets: Annotated[tuple[Graha, ...], Field(min_length=2)]

    def check(self, chart: ChartView) -> Result:
        signs = {chart.bodies[p].sign for p in self.planets}
        names = " and ".join(p.value for p in self.planets)
        if len(signs) == 1:
            return Result(
                holds=True, evidence=(f"{names} are together in {next(iter(signs)).english}",)
            )
        where = ", ".join(f"{p.value} in {chart.bodies[p].sign.english}" for p in self.planets)
        return Result(holds=False, evidence=(where,))


@register(
    "planet_aspected_by",
    "A planet receives a full aspect (graha drishti) from any of the given planets.",
)
class PlanetAspectedBy(Block):
    planet: Graha
    by: Planets

    def check(self, chart: ChartView) -> Result:
        target = chart.bodies[self.planet].sign
        # Traditional order (Sun, Moon, Mars, ...), whatever order the rule lists them in.
        aspecting = [
            g for g in Graha if g in self.by and g is not self.planet and chart.aspects(g, target)
        ]
        others = ", ".join(p.value for p in self.by)
        if aspecting:
            names = " and ".join(p.value for p in aspecting)
            verb = "s" if len(aspecting) == 1 else ""
            return Result(
                holds=True,
                evidence=(f"{names} aspect{verb} {self.planet.value} in {target.english}",),
            )
        return Result(
            holds=False,
            evidence=(f"{self.planet.value} in {target.english} is not aspected by {others}",),
        )


@register("planet_combust", "A planet is combust (too close to the Sun).")
class PlanetCombust(Block):
    planet: Graha

    def check(self, chart: ChartView) -> Result:
        combust = chart.is_combust(self.planet)
        return Result(
            holds=combust, evidence=(f"{self.planet.value} is {'' if combust else 'not '}combust",)
        )


@register("planet_retrograde", "A planet is retrograde.")
class PlanetRetrograde(Block):
    planet: Graha

    def check(self, chart: ChartView) -> Result:
        retro = chart.bodies[self.planet].retrograde
        return Result(
            holds=retro, evidence=(f"{self.planet.value} is {'' if retro else 'not '}retrograde",)
        )


@register(
    "house_occupants",
    "How many planets (optionally ignoring some) occupy a house, counted from a point.",
)
class HouseOccupants(Block):
    house: House
    counted_from: Reference = Field(default="Lagna", alias="from")
    ignore: tuple[Graha, ...] = ()
    at_least: int = Field(default=0, ge=0, le=9)
    at_most: int = Field(default=9, ge=0, le=9)

    def check(self, chart: ChartView) -> Result:
        present = [
            p
            for p in chart.occupants(self.house, counted_from=self.counted_from)
            if p not in self.ignore and p.value != self.counted_from
        ]
        count = len(present)
        where = f"the {ordinal(self.house)} house from {from_text(self.counted_from)}"
        listed = ", ".join(p.value for p in present) if present else "no planets"
        return Result(
            holds=self.at_least <= count <= self.at_most, evidence=(f"{where} has {listed}",)
        )


@register("planets_between_nodes", "All seven planets lie on one side of the Rahu-Ketu axis.")
class PlanetsBetweenNodes(Block):
    side: Literal["either", "rahu_to_ketu", "ketu_to_rahu"] = "either"

    def check(self, chart: ChartView) -> Result:
        rahu = chart.bodies[Graha.RAHU].longitude
        seven = [g for g in Graha if g not in (Graha.RAHU, Graha.KETU)]
        # Degrees travelled from Rahu, in the zodiac's direction; Ketu is at 180.
        offsets = {g: (chart.bodies[g].longitude - rahu) % 360 for g in seven}
        rahu_to_ketu = all(0 < o < 180 for o in offsets.values())
        ketu_to_rahu = all(180 < o < 360 for o in offsets.values())
        holds = {
            "either": rahu_to_ketu or ketu_to_rahu,
            "rahu_to_ketu": rahu_to_ketu,
            "ketu_to_rahu": ketu_to_rahu,
        }[self.side]
        if rahu_to_ketu:
            text = "all seven planets lie between Rahu and Ketu"
        elif ketu_to_rahu:
            text = "all seven planets lie between Ketu and Rahu"
        else:
            text = "planets lie on both sides of the Rahu-Ketu axis"
        return Result(holds=holds, evidence=(text,))
