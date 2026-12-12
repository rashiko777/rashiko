"""Kundali Milan report: Ashtakoota matching of two charts (wording in ``milan.yaml``)."""

import datetime as dt
from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

from jyotish_engine.ashtakoota import Matching, MoonFacts, match
from jyotish_engine.domain import Graha
from jyotish_engine.facts import ChartFacts
from jyotish_interpret.findings import Findings
from jyotish_server.reports import format as fmt
from jyotish_server.reports.config import ChartSpec, KundliConfig
from jyotish_server.reports.context import (
    ChartStyleChoice,
    ReportSubject,
    draw_charts,
)
from jyotish_server.reports.methodology import methodology
from jyotish_server.reports.tables import ChartView, Row, Table

_FROZEN = ConfigDict(frozen=True)
MANGAL_RULE = "mangal-dosha"
CHARTS = (
    ChartSpec(division=1, title="Rasi (D1)"),
    ChartSpec(division=9, title="Navamsa (D9)"),
)


class _Band(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    start: float = Field(alias="from")
    """The lowest total in this band."""
    label: str
    text: str


class _Mangal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    both: str
    one: str
    none: str


class MilanConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    title: str
    introduction: str
    kootas: dict[str, str]
    bands: tuple[_Band, ...]
    nadi_dosha: str
    bhakoot_dosha: str
    exceptions_intro: str
    mangal: _Mangal
    methodology_note: str


@cache
def milan_config() -> MilanConfig:
    path = Path(__file__).parent / "milan.yaml"
    return MilanConfig.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


class Person(BaseModel):
    model_config = _FROZEN

    role: str
    name: str
    details: tuple[tuple[str, str], ...]
    charts: tuple[ChartView, ...]
    mangal_dosha: bool


class MilanContext(BaseModel):
    model_config = _FROZEN

    title: str
    introduction: str
    time_unsure_note: str | None
    people: tuple[Person, Person]
    kootas: Table
    total: str
    band_label: str
    band_text: str
    doshas: tuple[str, ...]
    exceptions_intro: str
    exceptions: tuple[str, ...]
    mangal: str
    methodology: tuple[tuple[str, str], ...]
    methodology_note: str
    disclaimer: str
    footer: str


def _points(value: float) -> str:
    return f"{value:g}"


def _person(
    role: str,
    subject: ReportSubject,
    facts: ChartFacts,
    findings: Findings,
    style: ChartStyleChoice,
) -> Person:
    b, moon = facts.input, facts.planet_table.planets[Graha.MOON]
    return Person(
        role=role,
        name=subject.name,
        details=(
            ("Date of birth", fmt.date(b.local_date)),
            ("Time of birth", b.local_time.strftime("%H:%M:%S")),
            ("Place", subject.place),
            ("Lagna", facts.planet_table.lagna.rashi.english),
            ("Moon sign", moon.rashi.english),
            ("Nakshatra", f"{moon.nakshatra.english}, pada {moon.pada}"),
        ),
        charts=draw_charts(facts, CHARTS, style),
        mangal_dosha=MANGAL_RULE in findings.ids(),
    )


def build_milan_context(
    groom: tuple[ReportSubject, ChartFacts, Findings],
    bride: tuple[ReportSubject, ChartFacts, Findings],
    kundli_config: KundliConfig,
    *,
    chart_style: ChartStyleChoice,
    generated_at: dt.datetime,
) -> MilanContext:
    if generated_at.utcoffset() is None:
        raise ValueError("generated_at must be timezone-aware")
    config = milan_config()
    people = (_person("Groom", *groom, chart_style), _person("Bride", *bride, chart_style))
    result: Matching = match(
        MoonFacts.from_longitude(groom[1].planet_table.planets[Graha.MOON].longitude),
        MoonFacts.from_longitude(bride[1].planet_table.planets[Graha.MOON].longitude),
    )
    band = [b for b in config.bands if result.total >= b.start][-1]
    doshas = tuple(
        text
        for flag, text in (
            (result.nadi_dosha, config.nadi_dosha),
            (result.bhakoot_dosha, config.bhakoot_dosha),
        )
        if flag
    )
    with_mangal = [p for p in people if p.mangal_dosha]
    mangal = (
        config.mangal.both if len(with_mangal) == 2
        else config.mangal.one.format(name=with_mangal[0].name) if with_mangal
        else config.mangal.none
    )  # fmt: skip
    table = Table(
        title="The eight kootas",
        header=("Koota", "What it looks at", people[0].name, people[1].name, "Points"),
        rows=tuple(
            Row(
                cells=(
                    k.name,
                    config.kootas[k.name],
                    k.groom,
                    k.bride,
                    f"{_points(k.points)} of {_points(k.maximum)}",
                ),
                highlight=k.points == 0,
            )
            for k in result.kootas
        ),
    )
    unsure = [s.name for s, _f, _x in (groom, bride) if s.time_unsure]
    return MilanContext(
        title=config.title,
        introduction=config.introduction,
        time_unsure_note=(
            f"Birth time marked as uncertain for {' and '.join(unsure)}. The matching uses the "
            "Moon, which moves about one nakshatra a day, so it is rarely affected; the Lagna and "
            "Navamsa may be."
        )
        if unsure
        else None,
        people=people,
        kootas=table,
        total=f"{_points(result.total)} of 36",
        band_label=band.label,
        band_text=band.text,
        doshas=doshas,
        exceptions_intro=config.exceptions_intro,
        exceptions=tuple(f"{e.dosha} dosha: {e.reason}" for e in result.exceptions),
        mangal=mangal,
        methodology=methodology(groom[1].profile),
        methodology_note=config.methodology_note.format(variant=result.variant),
        disclaimer=kundli_config.disclaimer,
        footer=f"Prepared {fmt.date(generated_at.date())}",
    )
