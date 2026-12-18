"""Readings for each Vimshottari period, made specific to the chart: where the period's lord
stands, its dignity, and which houses it rules (classical texts read a period through them)."""

import datetime as dt
from collections.abc import Mapping

from pydantic import BaseModel, ConfigDict

from jyotish_engine.dignity import Dignity, Relationship, natural_relationship, sign_lord
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import ChartFacts
from jyotish_interpret.periods import HOUSE_THEMES, antar_text, maha_text
from jyotish_server.reports import format as fmt
from jyotish_server.reports.antardasha import Outlook, judge

_FROZEN = ConfigDict(frozen=True)
NOTABLE = {Dignity.EXALTED: "exalted", Dignity.MOOLATRIKONA: "in its moolatrikona sign",
           Dignity.OWN: "in its own sign", Dignity.DEBILITATED: "debilitated"}  # fmt: skip


_BACK_FIRST = (Rashi.ARIES, Rashi.TAURUS, Rashi.CANCER, Rashi.CAPRICORN)
"""Signs that rise back first (BPHS 4, Phaladeepika 1.8). Sagittarius is left out: BPHS says head
first, the others back first."""


class SubPeriodReading(BaseModel):
    model_config = _FROZEN

    title: str
    dates: str
    placement: str
    text: str
    outlook: Outlook
    judged: str
    """What helps and what slows it in this chart (BPHS 52-60)."""
    care: str
    """Care with health and the book's remedy, or empty."""
    running: bool


class PeriodReading(BaseModel):
    model_config = _FROZEN

    title: str
    dates: str
    placement: str
    unfolds: str
    """In which part of the period its results show most, or empty (BPHS 50.88-89)."""
    paragraphs: tuple[str, ...]
    running: bool
    past: bool = False
    """Over before the report was made."""
    subs: tuple[SubPeriodReading, ...]


def _ordinal(n: int) -> str:
    return f"{n}{'tsnrhtdd'[(n // 10 % 10 != 1) * (n % 10 < 4) * n % 10 :: 4]}"


def _name(g: Graha, *, capital: bool = False) -> str:
    if g in (Graha.SUN, Graha.MOON):
        return f"{'The' if capital else 'the'} {g.value}"
    return g.value


def _join(items: list[str]) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def ruled_houses(facts: ChartFacts, g: Graha) -> list[int]:
    lagna = int(facts.planet_table.lagna.rashi)
    return [h for h in range(1, 13) if sign_lord(Rashi((lagna + h - 1) % 12)) is g]


def placement(facts: ChartFacts, g: Graha, *, sub: bool = False) -> str:
    """e.g. "In your chart Saturn is in the 2nd house (Gemini) and rules the 9th and 10th
    houses: its periods bring forward money, family and speech; fortune, ...; career ..."."""
    row = facts.planet_table.planets[g]
    house, sign = row.house, row.rashi
    dignity = NOTABLE.get(facts.dignity.get(g))  # type: ignore[arg-type]
    where = f"{_name(g)} is in the {_ordinal(house)} house ({sign.english}"
    where += f", {dignity})" if dignity else ")"
    ruled = ruled_houses(facts, g)
    if ruled:
        houses = _join([_ordinal(h) for h in ruled])
        where += f" and rules the {houses} house{'s' if len(ruled) > 1 else ''}"
    else:
        where += (f"; it rules no sign and acts through its house and the lord of its sign, "
                  f"{_name(sign_lord(sign))}")  # fmt: skip
    themes = [HOUSE_THEMES[h] for h in dict.fromkeys([house, *ruled])]
    brings = "This sub-period brings forward" if sub else "Its periods bring forward"
    return f"In your chart {where}. {brings} {'; '.join(themes)}."


def unfolds(facts: ChartFacts, g: Graha) -> str:
    """When in its main period a planet gives most, from how its sign rises: head first at the
    start, both ways in the middle, back first at the end (BPHS 50.88-89; Jataka Parijata 18.24
    agrees on all but Pisces, which it lets work all through)."""
    sign = facts.planet_table.planets[g].rashi
    if sign is Rashi.SAGITTARIUS:
        return ""
    part = (
        "towards its end" if sign in _BACK_FIRST
        else "in its middle years" if sign is Rashi.PISCES
        else "early on"
    )  # fmt: skip
    return (
        f"{_name(g, capital=True)} stands in {sign.english}, so expect this period to show most of "
        f"what it brings {part} (BPHS 50.88-89)."
    )


def _dates(start: dt.datetime, end: dt.datetime, zone: dt.tzinfo) -> str:
    return f"{fmt.date(start.astimezone(zone).date())} to {fmt.date(end.astimezone(zone).date())}"


def dasha_readings(
    facts: ChartFacts,
    zone: dt.tzinfo,
    *,
    texts: Mapping[str, str] | None = None,
    until_age: int = 100,
) -> tuple[PeriodReading, ...]:
    """Every mahadasha of a life, from birth to ``until_age``, each with its sub-periods (as the
    larger reports give them; the running one is marked). ``texts`` are the active rule release's
    texts (Rule Studio edits); default: the repository's."""
    vim = facts.vimshottari
    running = {p.path for p in vim.current}
    now = next((m for m in vim.mahadashas if m.path in running), None)
    limit = facts.birth.utc + dt.timedelta(days=365.25 * until_age)
    readings = []
    for maha in vim.mahadashas:
        if maha.start >= limit:
            break
        subs = tuple(
            SubPeriodReading(
                title=f"{maha.lord.value}-{a.lord.value}",
                dates=_dates(a.start, a.end, zone),
                placement=placement(facts, a.lord, sub=True),
                text=antar_text(maha.lord, a.lord, texts),
                outlook=(judged := judge(facts, maha.lord, a.lord)).outlook,
                judged=judged.text,
                care=judged.care,
                running=a.path in running,
            )
            for a in vim.antardashas
            if a.path[0] is maha.lord and a.start_jd >= maha.start_jd and a.end_jd <= maha.end_jd
        )
        readings.append(
            PeriodReading(
                title=f"{maha.lord.value} mahadasha",
                dates=_dates(maha.start, maha.end, zone),
                placement=placement(facts, maha.lord),
                unfolds=unfolds(facts, maha.lord),
                paragraphs=tuple(
                    p.replace("\n", " ") for p in maha_text(maha.lord, texts).split("\n\n")
                ),
                running=maha.path in running,
                past=now is not None and maha.start_jd < now.start_jd,
                subs=subs,
            )
        )
    return tuple(readings)


class PratyantarGroup(BaseModel):
    model_config = _FROZEN

    title: str
    dates: str
    lines: tuple[tuple[str, str, str, bool], ...]
    """(title, dates, reading, running) for each pratyantar."""


def _acting(facts: ChartFacts, g: Graha) -> Graha:
    """Rahu and Ketu act for the lord of the sign they occupy."""
    if g in (Graha.RAHU, Graha.KETU):
        return sign_lord(facts.planet_table.planets[g].rashi)
    return g


def _with(facts: ChartFacts, antar: Graha, prat: Graha) -> str:
    if prat is antar:
        return "The sub-period's own lord repeats here, so its themes are at their clearest."
    a, p = _acting(facts, antar), _acting(facts, prat)
    who, other = _name(prat, capital=True), _name(antar)
    if a is p:
        return f"{who} and {other} act for the same planet here, so these weeks run in step."
    relation = natural_relationship(p, a)
    if relation in (Relationship.FRIEND, Relationship.GREAT_FRIEND):
        return f"{who} works well with {other}: these weeks run smoothly."
    if relation in (Relationship.ENEMY, Relationship.GREAT_ENEMY):
        return f"{who} works against {other}: allow for some friction."
    return f"{who} is neutral towards {other}: results follow effort."


def pratyantar_readings(facts: ChartFacts, zone: dt.tzinfo) -> tuple[PratyantarGroup, ...]:
    """The pratyantars of every sub-period of the main period running now, each read from where
    its lord stands and how it gets on with the sub-period's lord."""
    vim = facts.vimshottari
    running = {p.path for p in vim.current}
    maha = next((m for m in vim.mahadashas if m.path in running), None)
    if maha is None:
        return ()
    groups = []
    for antar in (a for a in vim.antardashas if a.path[0] is maha.lord):
        if not (maha.start_jd <= antar.start_jd < maha.end_jd):
            continue
        lines = []
        for p in vim.pratyantardashas:
            if p.path[:2] != antar.path:
                continue
            row = facts.planet_table.planets[p.lord]
            ruled = ruled_houses(facts, p.lord)
            rules = f" and rules the {_join([_ordinal(h) for h in ruled])}" if ruled else ""
            themes = "; ".join(HOUSE_THEMES[h] for h in dict.fromkeys([row.house, *ruled]))
            text = (
                f"{_name(p.lord, capital=True)} is in your {_ordinal(row.house)} house{rules}: "
                f"these weeks bring forward {themes}. {_with(facts, antar.lord, p.lord)}"
            )
            lines.append(("-".join(g.value for g in p.path), _dates(p.start, p.end, zone), text,
                          p.path in running))  # fmt: skip
        groups.append(
            PratyantarGroup(
                title=f"{maha.lord.value}-{antar.lord.value}",
                dates=_dates(antar.start, antar.end, zone),
                lines=tuple(lines),
            )
        )
    return tuple(groups)
