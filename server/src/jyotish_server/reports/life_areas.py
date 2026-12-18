"""The life-area chapters: each area's houses, lords, karakas, divisional chart and Ashtakavarga
weighed together, with the dasha periods that bring the area into focus (``life_areas.yaml``).

The weighing is a simple, transparent tally of classical factors (each listed in the chapter):
- the house lord in an angle or trine (or its own house) helps; in the 6th, 8th or 12th it asks
  for effort; exalted or in its own sign helps; debilitated asks for effort;
- Jupiter, Venus, Mercury and the Moon in the house, or Jupiter's or Venus's aspect, help; the
  Sun, Mars, Saturn, Rahu and Ketu in it, or Mars's or Saturn's aspect, ask for effort, except
  in the 3rd, 6th, 10th and 11th (upachaya houses), where they help;
- 30 or more Ashtakavarga points help; fewer than 25 ask for effort (the other way round in the
  6th, 8th and 12th);
- each karaka's dignity, its house and whether it is combust;
- the divisional chart's Lagna lord in an angle or trine helps; in the 6th, 8th or 12th it asks
  for effort.
"""

import datetime as dt
from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import julian_day_ut
from jyotish_engine.dignity import Dignity, sign_lord
from jyotish_engine.domain import Graha
from jyotish_engine.facts import LAGNA, ChartFacts
from jyotish_interpret.chart import ChartView
from jyotish_server.reports import format as fmt
from jyotish_server.reports.chapters import (
    Chapter,
    Passage,
    composed_passage,
    ordinal,
    points_in_words,
    the,
)
from jyotish_server.reports.chart_readings import chart_readings

_FROZEN = ConfigDict(frozen=True, extra="forbid")
BENEFICS = (Graha.JUPITER, Graha.VENUS, Graha.MERCURY, Graha.MOON)
MALEFICS = (Graha.SUN, Graha.MARS, Graha.SATURN, Graha.RAHU, Graha.KETU)
UPACHAYA = (3, 6, 10, 11)
GOOD_HOUSES = (1, 4, 5, 7, 9, 10)
DUSTHANA = (6, 8, 12)
FOCUS_YEARS = 20


class Area(BaseModel):
    model_config = _FROZEN

    key: str
    """e.g. "career": its chapter's key is "area-career"."""
    title: str
    houses: tuple[int, ...]
    karakas: tuple[Graha, ...]
    varga: int
    intro: str


class Verdicts(BaseModel):
    model_config = _FROZEN

    strong: str
    steady: str
    effort: str


class AreaTexts(BaseModel):
    model_config = _FROZEN

    intro: str
    areas: tuple[Area, ...]
    verdict: Verdicts


@cache
def area_texts() -> AreaTexts:
    path = Path(__file__).parent / "life_areas.yaml"
    return AreaTexts.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def _cap(text: str) -> str:
    return text[0].upper() + text[1:]


def _good_dignity(d: Dignity | None) -> bool:
    return d in (Dignity.EXALTED, Dignity.MOOLATRIKONA, Dignity.OWN)


def _weigh(facts: ChartFacts, view: ChartView, area: Area) -> tuple[list[str], list[str]]:
    helps: list[str] = []
    effort: list[str] = []
    for h in area.houses:
        name = f"the {ordinal(h)} house"
        lord = view.lord_of_house(h)
        where = facts.planet_table.planets[lord].house
        if where == h:
            helps.append(f"{_cap(name)}'s lord, {the(lord)}, sits in its own house.")
        elif where in GOOD_HOUSES:
            helps.append(
                f"{_cap(name)}'s lord, {the(lord)}, is in the {ordinal(where)} house, "
                f"{'an angle' if where in (1, 4, 7, 10) else 'a trine'}."
            )
        elif where in DUSTHANA:
            effort.append(
                f"{_cap(name)}'s lord, {the(lord)}, is in the {ordinal(where)} house, "
                "a difficult one."
            )
        upachaya = h in UPACHAYA
        for g in view.occupants(h):
            if g in BENEFICS or upachaya:
                helps.append(f"{_cap(the(g))} stands in {name}.")
            else:
                effort.append(f"{_cap(the(g))} stands in {name}.")
        sign = view.sign_of_house(h)
        for g in (Graha.JUPITER, Graha.VENUS):
            if view.aspects(g, sign) and g not in view.occupants(h):
                helps.append(f"{_cap(the(g))} aspects {name}.")
        for g in (Graha.MARS, Graha.SATURN):
            if view.aspects(g, sign) and g not in view.occupants(h):
                (helps if upachaya else effort).append(f"{g.value} aspects {name}.")
        if facts.ashtakavarga is not None:
            points = facts.ashtakavarga.sav[int(sign)]
            said = f"{_cap(name)} scores {points_in_words(h, points)}."
            hard = h in DUSTHANA  # there fewer points are the better ones
            if points >= 30:
                (effort if hard else helps).append(said)
            elif points < 25:
                (helps if hard else effort).append(said)
    lords = [view.lord_of_house(h) for h in area.houses]
    for g in dict.fromkeys([*lords, *area.karakas]):  # each planet weighed once
        row = facts.planet_table.planets[g]
        role = (
            "its lord and a significator" if g in lords and g in area.karakas
            else "its lord" if g in lords
            else "a significator"
        )  # fmt: skip
        who = f"{_cap(the(g))}, {role},"
        dignity = view.dignity_of(g)
        if _good_dignity(dignity):
            helps.append(f"{who} is strong in its sign ({dignity}).")
        elif dignity is Dignity.DEBILITATED:
            effort.append(f"{who} is debilitated.")
        if g not in lords:  # a lord's house was weighed above
            if row.house in DUSTHANA:
                effort.append(f"{who} is in the {ordinal(row.house)} house.")
            elif row.house in GOOD_HOUSES:
                helps.append(f"{who} is in the {ordinal(row.house)} house.")
        if facts.combust.get(g):
            effort.append(f"{who} is combust (close to the Sun).")
    signs = facts.vargas[area.varga]
    lagna = signs[LAGNA]
    lord = sign_lord(lagna)
    lord_house = (int(signs[lord.value]) - int(lagna)) % 12 + 1
    short = f"D{area.varga}"
    if lord_house in GOOD_HOUSES:
        helps.append(
            f"In the {short}, the Lagna lord ({the(lord)}) is in the {ordinal(lord_house)}."
        )
    elif lord_house in DUSTHANA:
        effort.append(
            f"In the {short}, the Lagna lord ({the(lord)}) is in the {ordinal(lord_house)}."
        )
    return helps, effort


def _activators(view: ChartView, area: Area) -> dict[Graha, str]:
    """The planets whose periods bring the area forward, with why."""
    why: dict[Graha, str] = {}
    for h in area.houses:
        why.setdefault(view.lord_of_house(h), f"rules your {ordinal(h)} house")
        for g in view.occupants(h):
            why.setdefault(g, f"stands in your {ordinal(h)} house")
    return why


def _focus(
    facts: ChartFacts, view: ChartView, area: Area, zone: dt.tzinfo, now: dt.datetime
) -> list[str]:
    why = _activators(view, area)
    start = julian_day_ut(now)
    end = start + FOCUS_YEARS * 365.25
    lines = []
    for a in facts.vimshottari.antardashas:
        if a.end_jd <= start or a.start_jd >= end or a.lord not in why:
            continue
        maha = a.path[0]
        both = " (the main period's lord too)" if maha in why and maha is not a.lord else ""
        begin = fmt.date(max(a.start, now).astimezone(zone).date())
        lines.append(
            f"{maha.value}-{a.lord.value}, {begin} to {fmt.date(a.end.astimezone(zone).date())}: "
            f"{the(a.lord)} {why[a.lord]}{both}."
        )
    return lines


def life_area_chapters(facts: ChartFacts, zone: dt.tzinfo, now: dt.datetime) -> list[Chapter]:
    """One chapter per life area (only when the birth time, and so the Lagna, is known)."""
    texts = area_texts()
    view = ChartView.from_facts(facts)
    topics = chart_readings().house_topics
    chapters: list[Chapter] = []
    for area in texts.areas:
        helps, effort = _weigh(facts, view, area)
        score = len(helps) - len(effort)
        verdict = (
            texts.verdict.strong
            if score >= 4
            else texts.verdict.effort
            if score <= 0
            else texts.verdict.steady
        )
        rows: list[tuple[str, str]] = []
        for h in area.houses:
            lord = view.lord_of_house(h)
            rows.append((
                f"{ordinal(h)} house",
                f"{view.sign_of_house(h).english}; lord {lord.value} in the "
                f"{ordinal(facts.planet_table.planets[lord].house)}",
            ))  # fmt: skip
            occupants = view.occupants(h)
            rows.append((
                f"Planets in the {ordinal(h)}",
                ", ".join(g.value for g in occupants) if occupants else "None",
            ))  # fmt: skip
        rows.append((
            "Significators",
            "; ".join(
                f"{g.value} in the {ordinal(facts.planet_table.planets[g].house)} "
                f"({facts.planet_table.planets[g].rashi.english})"
                for g in area.karakas
            ),
        ))  # fmt: skip
        signs = facts.vargas[area.varga]
        rows.append((
            f"D{area.varga}",
            f"Lagna {signs[LAGNA].english}; lord {sign_lord(signs[LAGNA]).value}",
        ))  # fmt: skip
        focus = _focus(facts, view, area, zone, now)
        passages: list[Passage] = [
            composed_passage("On balance", verdict),
            composed_passage(
                "What helps", *(helps or ["No single factor stands out in its favour."])
            ),
            composed_passage(
                "What asks for effort", *(effort or ["No single factor stands against it."])
            ),
            composed_passage(
                "When it comes into focus",
                f"These sub-periods (Vimshottari antardashas) of the next {FOCUS_YEARS} years are "
                "ruled by a planet that rules or occupies "
                + " and ".join(f"the {ordinal(h)} house ({topics[h]})" for h in area.houses)
                + ".",
                *(focus or ["None of them falls in the next twenty years."]),
            ),
        ]
        intro = " ".join(area.intro.split())
        if not chapters:  # how the chapters work, once
            intro = " ".join(texts.intro.split()) + " " + intro
        chapters.append(
            Chapter(
                title=area.title,
                intro=intro,
                facts=tuple(rows),
                passages=tuple(passages),
                group="Your life, area by area",
                key=f"area-{area.key}",
            )
        )
    return chapters
