"""Jaimini blocks: chara karakas (the planets ranked by degree in their sign)."""

from jyotish_engine.domain import Graha
from jyotish_engine.jaimini import Karaka, chara_karakas
from jyotish_interpret.blocks.base import Block, Result, register
from jyotish_interpret.chart import ChartView


@register("chara_karaka", "A planet holds a chara karaka role (e.g. Atmakaraka).")
class CharaKaraka(Block):
    planet: Graha
    karaka: Karaka

    def check(self, chart: ChartView) -> Result:
        rows = chara_karakas({g: b.longitude for g, b in chart.bodies.items()})
        actual = next(r for r in rows if r.karaka is self.karaka)
        return Result(
            holds=actual.graha is self.planet,
            evidence=(f"{actual.graha.value} is the {self.karaka.value}",),
        )
