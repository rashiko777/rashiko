"""How one sub-period (antardasha) turns out in this chart, by the rule that BPHS 52-60 repeats
for nearly every pair of planets:

- the sub-period's planet in an angle, a trine or the 11th from the Lagna, exalted or in its own
  sign: good; in the 6th, 8th or 12th or debilitated: hard;
- the same count again from the main period's planet;
- with Jupiter, Venus or the lord of the Lagna, 9th or 10th: better; with Saturn, Mars or Rahu:
  harder;
- when it rules the 2nd or 7th, or the stretch is a hard one, the book names a remedy. Where the
  book speaks of death, we say only to take care of your health.

Counting each point as one is ours, not the book's. Notes: docs/books/bphs/52-60-antardashas.md.
"""

from functools import cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.dignity import Dignity, sign_lord
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import ChartFacts
from jyotish_engine.transits import house_from
from jyotish_server.reports.chapters import ordinal, the

Outlook = Literal["Mostly good", "Mixed", "Take it steady"]
GOOD = (1, 4, 5, 7, 9, 10, 11)
HARD = (6, 8, 12)
_HIGH = {
    Dignity.EXALTED: "exalted",
    Dignity.MOOLATRIKONA: "in its moolatrikona sign",
    Dignity.OWN: "in its own sign",
}


class _Remedies(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    chapters: dict[Graha, int]
    remedies: dict[Graha, dict[Graha, str]]


@cache
def antardasha_remedies() -> _Remedies:
    path = Path(__file__).parent / "antardasha_remedies.yaml"
    return _Remedies.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


class Judgement(BaseModel):
    model_config = ConfigDict(frozen=True)

    outlook: Outlook
    text: str
    care: str
    """Care with health and the book's remedy; empty when the book asks for neither."""


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _listed(items: list[str]) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def _clauses(items: list[str]) -> str:
    """A list; three or more take semicolons, as the clauses hold commas of their own."""
    if len(items) < 3:
        return " and ".join(items)
    return f"{'; '.join(items[:-1])}; and {items[-1]}"


def judge(facts: ChartFacts, maha: Graha, antar: Graha) -> Judgement:
    planets = facts.planet_table.planets
    lagna = facts.planet_table.lagna.rashi
    row, name = planets[antar], the(antar)
    helps: list[str] = []
    slows: list[str] = []

    def place(house: int, phrase: str) -> None:
        if house in GOOD:
            helps.append(phrase)
        elif house in HARD:
            slows.append(phrase)

    place(row.house, f"stands in your {ordinal(row.house)} house")
    dignity = facts.dignity.get(antar)
    if dignity in _HIGH:
        helps.append(f"is strong, {_HIGH[dignity]}")
    elif dignity is Dignity.DEBILITATED:
        slows.append("is at its weakest (debilitated)")
    if antar is not maha:
        apart = house_from(planets[maha].rashi, row.rashi)
        where = "with" if apart == 1 else f"{ordinal(apart)} from"
        place(apart, f"is {where} {the(maha)}, the planet of the main period")
    lords = {sign_lord(Rashi((int(lagna) + h - 1) % 12)): h for h in (10, 9, 1)}
    company = [g for g in planets if g not in (antar, maha) and planets[g].rashi == row.rashi]
    if kind := [g for g in company if g in lords or g in (Graha.JUPITER, Graha.VENUS)]:
        named = [f"{the(g)} (ruler of your {ordinal(lords[g])} house)" if g in lords else the(g)
                 for g in kind]  # fmt: skip
        helps.append(f"keeps company with {_listed(named)}")
    if rough := [
        g for g in company if g not in kind and g in (Graha.SATURN, Graha.MARS, Graha.RAHU)
    ]:
        slows.append(f"shares its sign with {_listed([the(g) for g in rough])}")

    balance = len(helps) - len(slows)
    if (maha, antar) == (Graha.MARS, Graha.SATURN):  # BPHS 54.31-32
        slows.append("is a demanding partner for Mars even when well placed, says the book")
        balance = min(balance, 0)
    outlook: Outlook = (
        "Mostly good" if balance > 0 else "Take it steady" if balance < 0 else "Mixed"
    )
    parts = []
    if helps:
        parts.append(f"What helps: {name} {_clauses(helps)}.")
    if slows:
        parts.append(f"What slows it: {name} {_clauses(slows)}.")
    text = " ".join(parts) or (
        f"{_cap(name)} is neither in a strong place nor in a difficult one, so these months "
        "follow your own effort."
    )
    return Judgement(outlook=outlook, text=text, care=_care(lagna, maha, antar, outlook))


def _care(lagna: Rashi, maha: Graha, antar: Graha, outlook: Outlook) -> str:
    ruled = [h for h in (2, 7) if sign_lord(Rashi((int(lagna) + h - 1) % 12)) is antar]
    if not ruled and outlook != "Take it steady":
        return ""
    data = antardasha_remedies()
    remedy = data.remedies[maha].get(antar)
    lines = []
    if ruled:
        houses = _listed([ordinal(h) for h in ruled])
        lines.append(
            f"{_cap(the(antar))} rules your {houses} house{'s' if len(ruled) > 1 else ''}, so take "
            "a little more care of your health."
        )
    if remedy:
        shelter = (
            " (the book says a cow or buffalo; a shelter is how it is given today)"
            if "cow shelter" in remedy
            else ""
        )
        lines.append(
            f"For this pair Brihat Parashara Hora Shastra (chapter {data.chapters[maha]}) "
            f"names {remedy}{shelter}."
        )
    return " ".join(lines)
