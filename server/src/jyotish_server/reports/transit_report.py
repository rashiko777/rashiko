"""Chapters for the Comprehensive Vedic Horoscope: a slow planet's transit
read stay by stay, and the classical remedies (``remedies.yaml``) for the planets that need them.

A transit chapter lists each stay of Saturn, Jupiter or Rahu (with Ketu opposite) in a window:
its dates, the house it passes through from the Moon (and the Lagna), the dasha running, the
reading for that house (the same texts as the timeline), and for Saturn and Jupiter the
Ashtakavarga score of the sign. Saturn's chapter also lists the Sade Sati and dhaiya phases.
"""

import datetime as dt
from collections.abc import Iterable, Mapping
from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import julian_day_ut
from jyotish_engine.dignity import Dignity
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import ChartFacts
from jyotish_engine.transits import SaturnKind, house_from
from jyotish_interpret.chart import ChartView
from jyotish_interpret.periods import transit_text
from jyotish_server.reports.chapters import Chapter, Passage, composed_passage, ordinal
from jyotish_server.reports.timeline import _day, _saturn_events, ashtakavarga_score

_HERE = Path(__file__).parent
_STRICT = ConfigDict(frozen=True, extra="forbid")

_INTROS = {
    Graha.JUPITER: (
        "Jupiter, the great benefic, takes about a year to cross a sign and twelve years to go "
        "round the zodiac. Its transit is read from your Moon sign, the classical reference for "
        "gochara: from the 2nd, 5th, 7th, 9th and 11th signs it is counted favourable, bringing "
        "growth, wisdom, children, marriage and gains; from the others it asks for patience. "
        "Its results also depend on the dasha running and on the Ashtakavarga points of the "
        "sign it occupies, both given with each stay."
    ),
    Graha.SATURN: (
        "Saturn, the slowest of the visible planets, spends about two and a half years in a sign "
        "and thirty years going round the zodiac. From the Moon it is favourable from the 3rd, "
        "6th and 11th signs; from the 12th, 1st and 2nd it forms Sade Sati, from the 4th and 8th "
        "the dhaiya (Kantaka and Ashtama Shani). Saturn rewards steady effort and tests "
        "shortcuts; its results also depend on the dasha running and the Ashtakavarga points "
        "of its sign, given with each stay."
    ),
    Graha.RAHU: (
        "Rahu and Ketu, the Moon's nodes, always stand opposite each other and move backwards "
        "through the zodiac, spending about eighteen months in each sign. Rahu magnifies and "
        "pushes towards the new and unfamiliar; Ketu detaches and turns inward. From the Moon "
        "they are counted favourable from the 3rd, 6th and 11th signs. Each stay below gives "
        "both nodes, the houses they pass through and the dasha running."
    ),
}
_TITLES = {
    Graha.JUPITER: "Jupiter in transit",
    Graha.SATURN: "Saturn in transit",
    Graha.RAHU: "Rahu and Ketu in transit",
}


def _where(facts: ChartFacts, planet: Graha, house: int, lagna_known: bool, sign: str) -> str:
    text = f"{planet.value} in {sign}: the {ordinal(house)} sign from your Moon"
    if lagna_known:
        lagna_house = (house - 1 + _moon_from_lagna(facts)) % 12 + 1
        text += f" and your {ordinal(lagna_house)} house"
    return text + "."


def _moon_from_lagna(facts: ChartFacts) -> int:
    moon = facts.planet_table.planets[Graha.MOON].rashi
    return (int(moon) - int(facts.planet_table.lagna.rashi)) % 12


def _dasha_at(facts: ChartFacts, jd: float) -> str | None:
    antar = next((a for a in facts.vimshottari.antardashas if a.start_jd <= jd < a.end_jd), None)
    if antar is None:
        return None
    maha = antar.path[0].value
    return f"Dasha running as it begins: {maha} main period, {antar.lord.value} sub-period."


def transit_chapter(
    facts: ChartFacts,
    planet: Graha,
    start: dt.date,
    end: dt.date,
    zone: dt.tzinfo,
    *,
    texts: Mapping[str, str] | None = None,
    lagna_known: bool = True,
) -> Chapter:
    """``planet`` (Jupiter, Saturn or Rahu, which brings Ketu) from ``start`` to ``end``."""
    transits = facts.transits
    assert transits is not None, "the transit chapters need the chart's transits"
    lo = julian_day_ut(dt.datetime.combine(start, dt.time(0), zone))
    hi = julian_day_ut(dt.datetime.combine(end, dt.time(0), zone))
    passages: list[Passage] = []
    natal = facts.planet_table.planets[planet]
    for span in transits.spans[planet]:
        if span.end_jd <= lo or span.start_jd >= hi:
            continue
        house = house_from(span.sign, transits.moon_sign)
        back = span.retrograde_entry and planet in (Graha.SATURN, Graha.JUPITER)
        if span.start_jd < lo:
            dates = f"until {_day(span.end_jd, zone)} (already there on {_day(lo, zone)})"
        else:
            dates = f"{_day(span.start_jd, zone)} to {_day(span.end_jd, zone)}"
        paragraphs = [_where(facts, planet, house, lagna_known, span.sign.english)]
        if back:
            paragraphs.append(f"{planet.value} enters this sign moving backwards (retrograde).")
        paragraphs.append(transit_text(planet, house, texts))
        ketu_sign = Rashi((int(span.sign) + 6) % 12)
        if planet is Graha.RAHU:
            ketu_house = house_from(ketu_sign, transits.moon_sign)
            paragraphs.append(_where(facts, Graha.KETU, ketu_house, lagna_known, ketu_sign.english))
            paragraphs.append(transit_text(Graha.KETU, ketu_house, texts))
        if lagna_known:
            score = ashtakavarga_score(facts, planet, span.sign)
            if score:
                paragraphs.append(score)
            dasha = _dasha_at(facts, max(span.start_jd, lo))
            if dasha:
                paragraphs.append(dasha)
        if span.sign is natal.rashi and planet is not Graha.RAHU:
            paragraphs.append(
                f"This is {planet.value}'s return to the sign it occupied at your birth: "
                "tradition reads it as the close of one chapter and the start of the next in "
                f"the matters {planet.value} governs in your chart."
            )
        heading = f"{planet.value} in {span.sign.english}"
        if planet is Graha.RAHU:
            heading = f"Rahu in {span.sign.english}, Ketu in {ketu_sign.english}"
        passages.append(composed_passage(f"{heading}: {dates}", *paragraphs))
    if planet is Graha.SATURN:
        for event in _saturn_events(facts, zone, lo, hi):
            passages.append(composed_passage(f"{event.title}: {event.date}", event.text or ""))
    birth = f"{natal.rashi.english}"
    if lagna_known:
        natal_house = (int(natal.rashi) - int(facts.planet_table.lagna.rashi)) % 12 + 1
        birth += f", your {ordinal(natal_house)} house"
    rows: list[tuple[str, str]] = [
        ("Period read", f"{_day(lo, zone)} to {_day(hi, zone)}"),
        (f"{planet.value} at your birth", birth),
        ("Your Moon sign", transits.moon_sign.english),
    ]
    if planet is Graha.RAHU:
        ketu = facts.planet_table.planets[Graha.KETU].rashi.english
        rows.insert(2, ("Ketu at your birth", ketu))
    return Chapter(
        title=_TITLES[planet],
        intro=_INTROS[planet],
        facts=tuple(rows),
        passages=tuple(passages),
        group="Your transits",
        key=f"transit-{planet.value}",
    )


class PlanetRemedy(BaseModel):
    model_config = _STRICT

    deity: str
    day: str
    mantra: str
    worship: str
    gifts: str
    conduct: str


class RemedyTexts(BaseModel):
    model_config = _STRICT

    intro: str
    reasons: dict[str, str]
    planets: dict[Graha, PlanetRemedy]


@cache
def remedy_texts() -> RemedyTexts:
    data = yaml.safe_load((_HERE / "remedies.yaml").read_text(encoding="utf-8"))
    texts = RemedyTexts.model_validate(data)
    assert set(texts.planets) == set(Graha), "a remedy for every planet"
    return texts


def remedy_reasons(
    facts: ChartFacts, view: ChartView, now: dt.datetime, zone: dt.tzinfo, lagna_known: bool
) -> dict[Graha, list[str]]:
    """The planets that most need support, each with why: weak dignity, combust, in a difficult
    house, ruling the running dasha, or Saturn in Sade Sati."""
    texts = remedy_texts().reasons
    reasons: dict[Graha, list[str]] = {}

    def add(g: Graha, key: str, **extra: str) -> None:
        reasons.setdefault(g, []).append(texts[key].format(planet=_name(g), **extra))

    jd = julian_day_ut(now)
    for g in Graha:
        dignity = view.dignity_of(g)
        if dignity is Dignity.DEBILITATED:
            add(g, "debilitated")
        elif dignity is Dignity.GREAT_ENEMY:
            add(g, "enemy")
        if g is not Graha.SUN and facts.combust.get(g):
            add(g, "combust")
        if lagna_known:
            house = view.house_of(g.value)
            if house in (6, 8, 12):
                add(g, "dusthana", house=ordinal(house))
    if lagna_known:
        vim = facts.vimshottari
        maha = next((m for m in vim.mahadashas if m.start_jd <= jd < m.end_jd), None)
        antar = next((a for a in vim.antardashas if a.start_jd <= jd < a.end_jd), None)
        if maha is not None:
            add(maha.lord, "maha", until=_day(maha.end_jd, zone))
        if antar is not None and (maha is None or antar.lord is not maha.lord):
            add(antar.lord, "antar", until=_day(antar.end_jd, zone))
    if facts.transits is not None:
        for period in facts.transits.saturn_periods:
            if period.kind is SaturnKind.SADE_SATI and period.start_jd <= jd < period.end_jd:
                add(Graha.SATURN, "sade_sati", until=_day(period.end_jd, zone))
    return reasons


def _name(g: Graha) -> str:
    return f"The {g.value}" if g in (Graha.SUN, Graha.MOON) else g.value


def remedies_chapter(reasons: Mapping[Graha, Iterable[str]]) -> Chapter:
    """One passage per planet that needs support (in the planets' order), with why."""
    texts = remedy_texts()
    passages = []
    for g in Graha:
        why = list(reasons.get(g, ()))
        if not why:
            continue
        r = texts.planets[g]
        passages.append(
            composed_passage(
                f"Remedies for {g.value}",
                "Why: " + " ".join(why),
                f"Deity: {r.deity}. Day: {r.day}.",
                f"Mantra: {r.mantra}.",
                f"Worship: {' '.join(r.worship.split())}",
                f"Gifts (dana): {r.gifts}",
                f"Conduct: {r.conduct}",
            )
        )
    return Chapter(
        title="Remedies from the classical texts",
        intro=" ".join(texts.intro.split()),
        passages=tuple(passages),
        group="Remedies",
        key="remedies",
    )
