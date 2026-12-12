"""Shadbala pages (Brihat Kundali): the six strengths of each planet in a table, the detailed
sub-components, and a reading of which planets are strong enough to deliver their results.

The engine's Shadbala is not yet verified against Jagannatha Hora; the Brihat Kundali is not on
sale until it is (see ``jyotish_engine.shadbala``)."""

from pydantic import BaseModel, ConfigDict

from jyotish_engine.dignity import PLANETS
from jyotish_engine.domain import Graha
from jyotish_engine.facts import ChartFacts
from jyotish_engine.shadbala import REQUIRED_RUPAS, build_shadbala, shadbala_input
from jyotish_server.reports.chart_readings import chart_readings, ordinal
from jyotish_server.reports.tables import Row, Table

_FROZEN = ConfigDict(frozen=True, extra="forbid")
SOURCES = {
    "sthana": "position (sthana bala)",
    "dig": "direction (dig bala)",
    "kala": "time of birth (kala bala)",
    "chesta": "motion (chesta bala)",
    "naisargika": "its natural strength (naisargika bala)",
    "drik": "the aspects it receives (drik bala)",
}
COMPONENT_NAMES = {
    "uchcha": "Uchcha", "saptavargaja": "Saptavargaja", "ojhayugma": "Ojhayugma",
    "kendradi": "Kendradi", "drekkana": "Drekkana", "dig": "Dig", "nathonnatha": "Nathonnatha",
    "paksha": "Paksha", "tribhaga": "Tribhaga", "abda": "Abda", "masa": "Masa", "vara": "Vara",
    "hora": "Hora", "ayana": "Ayana", "chesta": "Chesta", "naisargika": "Naisargika",
    "drik": "Drik",
}  # fmt: skip


class ShadbalaPages(BaseModel):
    model_config = _FROZEN

    intro: str
    summary: Table
    details: Table
    readings: tuple[tuple[str, str], ...]


def _name(g: Graha, capital: bool = False) -> str:
    if g in (Graha.SUN, Graha.MOON):
        return f"{'The' if capital else 'the'} {g.value}"
    return g.value


def shadbala_pages(facts: ChartFacts) -> ShadbalaPages:
    s = build_shadbala(shadbala_input(facts))
    ranked = sorted(PLANETS, key=lambda g: -s.ratio(g))
    rank = {g: i + 1 for i, g in enumerate(ranked)}
    summary = Table(
        title="Shadbala (virupas; 60 virupas = 1 rupa)",
        header=(
            "Planet",
            "Sthana",
            "Dig",
            "Kala",
            "Chesta",
            "Naisargika",
            "Drik",
            "Total",
            "Rupas",
            "Required",
            "Ratio",
            "Rank",
        ),
        rows=tuple(
            Row(
                cells=(
                    g.value,
                    *(f"{getattr(p, k):.1f}" for k in SOURCES),
                    f"{p.total:.1f}",
                    f"{p.rupas:.2f}",
                    f"{REQUIRED_RUPAS[g]:.1f}",
                    f"{s.ratio(g):.2f}",
                    str(rank[g]),
                ),
                highlight=rank[g] == 1,
            )
            for g, p in s.planets.items()
        ),
    )
    details = Table(
        title="Shadbala in detail (virupas)",
        header=("Part", *(g.value[:3] for g in PLANETS)),
        rows=tuple(
            Row(cells=(label, *(f"{s.planets[g].components[key]:.1f}" for g in PLANETS)))
            for key, label in COMPONENT_NAMES.items()
        ),
    )
    topics = chart_readings().house_topics
    readings = []
    for g in ranked:
        p = s.planets[g]
        ratio = s.ratio(g)
        best = max(SOURCES, key=lambda k: getattr(p, k) - (60 if k == "naisargika" else 0))
        house = facts.planet_table.planets[g].house
        verdict = (
            "comfortably above the strength the texts require, so it can deliver its results "
            "fully" if ratio >= 1.3
            else "above the strength the texts require, so its results come reliably"
            if ratio >= 1.0
            else "below the strength the texts require, so its results need support from "
            "the rest of the chart and from effort"
        )  # fmt: skip
        readings.append((
            f"{_name(g, True)}: {p.rupas:.2f} rupas ({ratio:.2f} of the required)",
            f"{_name(g, True)} is {verdict}. Its main source of strength is {SOURCES[best]}. "
            f"It stands in your {ordinal(house)} house, so its strength shows in {topics[house]}.",
        ))  # fmt: skip
    return ShadbalaPages(
        intro=(
            'Shadbala ("six strengths") is Parashara\'s measure of how able each planet is to '
            "give its results: from its position, direction, the time of birth, its motion, its "
            "natural strength and the aspects it receives. Each planet needs a minimum (from 5 "
            "rupas for the Sun, Mars and Saturn to 7 for Mercury); the ratio shows how far above "
            "or below it the planet stands. A strong planet's periods and significations come "
            "through clearly; a weak one's need support."
        ),
        summary=summary,
        details=details,
        readings=tuple(readings),
    )
