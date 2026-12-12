"""Ashtakavarga, read (Brihat Kundali): for each planet its strongest and weakest signs, what they
mean for its transits, its own sign's points and the full prastara table (which reference point
gives a bindu to which sign); and the strongest and weakest houses by the Sarvashtakavarga.

Rules used (BPHS, Ashtakavarga chapters): a planet transiting a sign with 4 or more of its own
bindus gives good results, with fewer it gives weaker ones; a house with 28 or more SAV bindus
is above the average (337 / 12)."""

from pydantic import BaseModel, ConfigDict

from jyotish_engine.classical import ASHTAKAVARGA_PLANETS, ashtakavarga_table
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import LAGNA, ChartFacts
from jyotish_server.reports import format as fmt
from jyotish_server.reports.chart_readings import chart_readings, ordinal
from jyotish_server.reports.tables import Row, Table

_FROZEN = ConfigDict(frozen=True, extra="forbid")
GOOD = 4


class PlanetAshtakavarga(BaseModel):
    model_config = _FROZEN

    heading: str
    paragraphs: tuple[str, ...]
    prastara: Table


class AshtakavargaReadings(BaseModel):
    model_config = _FROZEN

    intro: str
    planets: tuple[PlanetAshtakavarga, ...]
    houses: tuple[str, ...]


def _name(g: Graha, capital: bool = False) -> str:
    if g in (Graha.SUN, Graha.MOON):
        return f"{'The' if capital else 'the'} {g.value}"
    return g.value


def _and(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _signs(items: list[Rashi]) -> str:
    return _and([s.english for s in items])


def ashtakavarga_readings(facts: ChartFacts) -> AshtakavargaReadings | None:
    av = facts.ashtakavarga
    if av is None:
        return None
    lagna = facts.planet_table.lagna.rashi
    signs = facts.vargas[1]
    table = ashtakavarga_table()
    topics = chart_readings().house_topics

    def house(sign: Rashi) -> int:
        return (int(sign) - int(lagna)) % 12 + 1

    planets = []
    for g in ASHTAKAVARGA_PLANETS:
        points = av.bav[g]
        order = sorted(Rashi, key=lambda s: (-points[int(s)], int(s)))
        top = [s for s in order if points[int(s)] >= max(points) - 1][:3]
        low = [s for s in reversed(order) if points[int(s)] <= min(points) + 1][:3]
        good = [s for s in Rashi if points[int(s)] >= GOOD]
        own = facts.planet_table.planets[g].rashi
        own_points = points[int(own)]
        paragraphs = (
            f"{_name(g, True)} has {sum(points)} bindus in all. Its strongest signs are "
            f"{_signs(top)} (your "
            + _and([ordinal(house(s)) for s in top])
            + f" house{'s' if len(top) > 1 else ''}), and its weakest {_signs(low)}.",
            f"Tradition reads {_name(g)}'s transits through this table: in a sign where it has "
            f"{GOOD} or more of its own bindus it gives good results, in the others weaker ones. "
            f"For you, its helpful signs are {_signs(good)}."
            if good
            else f"{_name(g, True)} has fewer than {GOOD} bindus in every sign, so its transits "
            "are read mostly from other factors.",
            f"At your birth {_name(g)} stands in {own.english} with {own_points} of its own "
            "bindus: "
            + (
                "a strong position, so the matters of its house "
                f"({topics[house(own)]}) are well supported."
                if own_points >= 5
                else "an average position."
                if own_points == GOOD
                else "a weak position, so the matters of its house "
                f"({topics[house(own)]}) need more effort."
            ),
        )
        refs = [*(p.value for p in ASHTAKAVARGA_PLANETS), LAGNA]
        rows = []
        for ref in refs:
            given = {(int(signs[ref]) + h - 1) % 12 for h in table.tables[g][ref]}
            rows.append(Row(cells=(ref, *("1" if int(s) in given else "" for s in Rashi))))
        rows.append(Row(cells=("Total", *(str(points[int(s)]) for s in Rashi)), highlight=True))
        planets.append(
            PlanetAshtakavarga(
                heading=f"{_name(g, True)}'s Ashtakavarga",
                paragraphs=paragraphs,
                prastara=Table(
                    title=f"Prastara: who gives {_name(g)} its bindus",
                    header=("From", *(fmt.SIGN_ABBREVIATIONS[s] for s in Rashi)),
                    rows=tuple(rows),
                ),
            )
        )
    by_house = sorted(range(1, 13), key=lambda h: -av.sav[(int(lagna) + h - 1) % 12])

    def line(h: int) -> str:
        return f"the {ordinal(h)} ({av.sav[(int(lagna) + h - 1) % 12]} bindus: {topics[h]})"

    houses = (
        "By the Sarvashtakavarga, your strongest houses are "
        + "; ".join(line(h) for h in by_house[:3])
        + ". Matters of these houses come more easily, and transits through them tend to help.",
        "Your weakest houses are "
        + "; ".join(line(h) for h in by_house[-3:])
        + ". These matters need more patience; strength elsewhere in the chart can make up "
        "for it.",
    )
    return AshtakavargaReadings(
        intro=(
            "Ashtakavarga measures, sign by sign, how much support each planet receives from "
            "the others and from the Lagna. Each of eight reference points gives a planet a "
            "bindu (a point) in certain signs counted from itself; the totals show where the "
            "planet works well and where its transits help. The tables below show every bindu "
            "and where it comes from."
        ),
        planets=tuple(planets),
        houses=houses,
    )
