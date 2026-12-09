"""Blocks about where planets are: house, sign, dignity."""

from typing import Annotated

from pydantic import BeforeValidator, Field

from jyotish_engine.dignity import Dignity
from jyotish_engine.domain import Graha
from jyotish_engine.nakshatra import Nakshatra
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


@register("planet_in_house", "A planet is in one of the given houses, counted from a point.")
class PlanetInHouse(Block):
    planet: Graha
    counted_from: Reference = Field(default="Lagna", alias="from")
    houses: Annotated[tuple[House, ...], Field(min_length=1)]

    def check(self, chart: ChartView) -> Result:
        house = chart.house_of(self.planet.value, counted_from=self.counted_from)
        sign = chart.bodies[self.planet].sign.english
        return Result(
            holds=house in self.houses,
            evidence=(
                f"{self.planet.value} is in the {ordinal(house)} house from "
                f"{from_text(self.counted_from)} ({sign})",
            ),
        )


@register("planet_in_sign", "A planet is in one of the given signs.")
class PlanetInSign(Block):
    planet: Graha
    signs: Annotated[tuple[Sign, ...], Field(min_length=1)]

    def check(self, chart: ChartView) -> Result:
        sign = chart.bodies[self.planet].sign
        return Result(
            holds=sign in self.signs, evidence=(f"{self.planet.value} is in {sign.english}",)
        )


@register("planet_dignity", "A planet has one of the given dignities.")
class PlanetDignity(Block):
    planet: Graha
    dignities: Annotated[tuple[Dignity, ...], Field(min_length=1)]

    def _sign(self, chart: ChartView) -> str:
        return chart.bodies[self.planet].sign.english

    def check(self, chart: ChartView) -> Result:
        dignity = chart.dignity_of(self.planet)
        if dignity is None:
            return Result(
                holds=False, evidence=(f"{self.planet.value} has no dignity (lunar node)",)
            )
        return Result(
            holds=dignity in self.dignities,
            evidence=(f"{self.planet.value} is {dignity.value} in {self._sign(chart)}",),
        )


NakshatraName = Annotated[
    Nakshatra, BeforeValidator(lambda v: Nakshatra.from_name(v) if isinstance(v, str) else v)
]


@register("point_in_sign", "The Lagna or a planet is in one of the given signs.")
class PointInSign(Block):
    point: Reference
    signs: Annotated[tuple[Sign, ...], Field(min_length=1)]

    def check(self, chart: ChartView) -> Result:
        sign = chart.sign_of(self.point)
        name = "The Lagna" if self.point == "Lagna" else self.point
        return Result(holds=sign in self.signs, evidence=(f"{name} is in {sign.english}",))


@register("point_in_nakshatra", "The Lagna or a planet is in one of the given nakshatras.")
class PointInNakshatra(Block):
    point: Reference
    nakshatras: Annotated[tuple[NakshatraName, ...], Field(min_length=1)]

    def check(self, chart: ChartView) -> Result:
        nakshatra = chart.nakshatra_of(self.point)
        name = "The Lagna" if self.point == "Lagna" else self.point
        return Result(
            holds=nakshatra in self.nakshatras,
            evidence=(f"{name} is in {nakshatra.english} nakshatra",),
        )


@register("always", "Applies to every chart (dasha period readings).")
class Always(Block):
    def check(self, chart: ChartView) -> Result:
        return Result(holds=True, evidence=("applies to every chart",))
