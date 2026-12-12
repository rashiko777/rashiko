"""Jaimini readings (Brihat Kundali): each chara karaka, the Karakamsha, the Arudha Lagna with the
planets in the 11th and 12th from it, and the Upapada with the 2nd from it (``jaimini.yaml``).

Rules (Jaimini Sutras): planets in the 11th from the Arudha Lagna bring gains and in the 12th
expenses; benefics in the 2nd from the Upapada sustain a marriage and malefics strain it."""

from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.dignity import sign_lord
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import ChartFacts
from jyotish_server.reports.chart_readings import chart_readings, ordinal

_FROZEN = ConfigDict(frozen=True, extra="forbid")
BENEFICS = (Graha.JUPITER, Graha.VENUS, Graha.MERCURY, Graha.MOON)


class JaiminiTexts(BaseModel):
    model_config = _FROZEN

    intro: str
    karakas: dict[str, str]
    karakamsha: dict[str, str]
    arudha_lagna: dict[int, str]


@cache
def jaimini_texts() -> JaiminiTexts:
    path = Path(__file__).parent / "jaimini.yaml"
    return JaiminiTexts.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


class JaiminiReadings(BaseModel):
    model_config = _FROZEN

    intro: str
    readings: tuple[tuple[str, tuple[str, ...]], ...]


def _name(g: Graha, capital: bool = False) -> str:
    if g in (Graha.SUN, Graha.MOON):
        return f"{'The' if capital else 'the'} {g.value}"
    return g.value


def _in(facts: ChartFacts, sign: Rashi) -> list[Graha]:
    return [g for g in Graha if facts.planet_table.planets[g].rashi is sign]


def _cap(text: str) -> str:
    return text[0].upper() + text[1:]


def _list(planets: list[Graha]) -> str:
    names = [_name(g) for g in planets]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def jaimini_readings(facts: ChartFacts) -> JaiminiReadings | None:
    j = facts.jaimini
    if j is None:
        return None
    texts = jaimini_texts()
    nature = chart_readings().planet_nature
    topics = chart_readings().house_topics
    lagna = facts.planet_table.lagna.rashi

    def house(sign: Rashi, base: Rashi = lagna) -> int:
        return (int(sign) - int(base)) % 12 + 1

    def nth(sign: Rashi, n: int) -> Rashi:
        return Rashi((int(sign) + n - 1) % 12)

    readings: list[tuple[str, tuple[str, ...]]] = []
    karakas = tuple(
        f"{row.karaka.value} ({_name(row.graha)}): {texts.karakas[row.karaka.value]}. "
        f"{_name(row.graha, True)} brings its {nature[row.graha]} to this role, and stands in "
        f"your {ordinal(facts.planet_table.planets[row.graha].house)} house."
        for row in j.karakas
    )
    readings.append(("The chara karakas", karakas))
    ak = j.atmakaraka
    in_k = [g for g in Graha if g is not ak and facts.vargas[9][g.value] is j.karakamsha]
    readings.append((
        f"The Karakamsha: {j.karakamsha.english}",
        (
            f"The Karakamsha is the Navamsa sign of your Atmakaraka, {_name(ak)}. "
            + texts.karakamsha[j.karakamsha.english],
            (f"In the Navamsa, {_list(in_k)} stand{'s' if len(in_k) == 1 else ''} in the "
             f"Karakamsha, adding {'its' if len(in_k) == 1 else 'their'} colour to the "
             "soul's path.")
            if in_k else "No planet but the Atmakaraka itself stands in the Karakamsha.",
        ),
    ))  # fmt: skip
    al = j.arudha_lagna
    gains, losses = _in(facts, nth(al, 11)), _in(facts, nth(al, 12))
    readings.append((
        f"The Arudha Lagna: {al.english}, your {ordinal(house(al))} house",
        (
            texts.arudha_lagna[house(al)],
            (f"{_cap(_list(gains))} "
             f"in the 11th from it bring{'s' if len(gains) == 1 else ''} gains and support to "
             "your standing.") if gains
            else "No planet stands in the 11th from it, so gains follow the rest of the chart.",
            (f"{_cap(_list(losses))} in the 12th from it "
             f"add{'s' if len(losses) == 1 else ''} to expenses; spend with care.") if losses
            else "No planet stands in the 12th from it, which keeps expenses in check.",
        ),
    ))  # fmt: skip
    ul = j.upapada
    second = _in(facts, nth(ul, 2))
    good = [g for g in second if g in BENEFICS]
    hard = [g for g in second if g not in BENEFICS]
    lord = sign_lord(ul)
    lord_house = facts.planet_table.planets[lord].house
    lines = [
        f"The Upapada, the Arudha of the 12th house, is read for marriage. Yours is in "
        f"{ul.english}, your {ordinal(house(ul))} house; its lord, {_name(lord)}, is in your "
        f"{ordinal(lord_house)} house, linking marriage with {topics[lord_house]}.",
    ]
    if good:
        lines.append(f"{_cap(_list(good))} in the 2nd from it "
                     "sustain the marriage.")  # fmt: skip
    if hard:
        lines.append(f"{_cap(_list(hard))} in the 2nd from it ask "
                     "for patience and care in married life.")  # fmt: skip
    if not second:
        lines.append("No planet stands in the 2nd from it; the marriage follows its lord.")
    readings.append((f"The Upapada: {ul.english}", tuple(lines)))
    return JaiminiReadings(intro=" ".join(texts.intro.split()), readings=tuple(readings))
