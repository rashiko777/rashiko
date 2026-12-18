"""Kundli Milan report: the Ashtakoota matching of two charts, read koota by koota, with the doshas
and their exceptions, Rajju and Vedha, each chart's 7th house, and remedies (wording in
``milan.yaml``)."""

import datetime as dt
from collections.abc import Sequence
from functools import cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from jyotish_engine.ashtakoota import Koota, Matching, MoonFacts, match
from jyotish_engine.dignity import Dignity, sign_lord
from jyotish_engine.domain import Graha
from jyotish_engine.extended_matching import extended_match
from jyotish_engine.facts import ChartFacts
from jyotish_interpret.chart import ChartView as NatalView
from jyotish_interpret.findings import Findings
from jyotish_server.reports import format as fmt
from jyotish_server.reports.chapters import ordinal
from jyotish_server.reports.config import ChartSpec, KundliConfig
from jyotish_server.reports.context import (
    ChartStyleChoice,
    ReportSubject,
    draw_charts,
)
from jyotish_server.reports.manglik import ManglikCheck, manglik_check
from jyotish_server.reports.methodology import methodology
from jyotish_server.reports.tables import ChartView, Row, Table

_FROZEN = ConfigDict(frozen=True)
Level = Literal["High", "Moderate", "Low"]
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
    tier: str
    """The classical name of the band."""
    hindi: str
    text: str


class _Koota(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    hindi: str
    area: str
    about: str
    high: str
    moderate: str | None = None
    """Only for the kootas that have a middle score."""
    low: str
    question: str


class _Flag(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    absent: str
    present: str


class _Mangal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    both: str
    one: str
    none: str


class MilanConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    title: str
    introduction: str
    kootas: dict[str, _Koota]
    bands: tuple[_Band, ...]
    nadi_dosha: str
    bhakoot_dosha: str
    gana_dosha: str
    exceptions_intro: str
    mangal: _Mangal
    dosha_absent: dict[str, str]
    extended_intro: str
    rajju: _Flag
    vedha: _Flag
    beyond_intro: str
    remedies: dict[str, str | tuple[str, ...]]
    """``intro`` and ``none``, and the remedies by dosha."""
    questions_intro: str
    common_questions: tuple[str, ...]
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
    manglik: ManglikCheck
    beyond: tuple[tuple[str, str], ...]
    """The 7th house, its lord, Venus and Jupiter."""
    strengths: str
    """What is well placed among them, in a sentence."""


class KootaCard(BaseModel):
    """One koota read for this couple."""

    model_config = _FROZEN

    name: str
    hindi: str
    area: str
    about: str
    groom: str
    bride: str
    points: str
    share: int
    """Points as a percentage, for the bar."""
    level: Level
    text: str


class DoshaCard(BaseModel):
    """One dosha: whether it is there, and why it does or does not stand."""

    model_config = _FROZEN

    name: str
    status: Literal["Not present", "Cancelled", "Present"]
    text: str
    reasons: tuple[str, ...] = ()
    """The exceptions that set it aside."""


class MilanContext(BaseModel):
    model_config = _FROZEN

    title: str
    introduction: str
    time_unsure_note: str | None
    people: tuple[Person, Person]
    kootas: Table
    total: str
    total_share: int
    tier: str
    tier_hindi: str
    band_label: str
    band_text: str
    summary: tuple[str, ...]
    cards: tuple[KootaCard, ...]
    doshas: tuple[DoshaCard, ...]
    extended_intro: str
    extended: tuple[DoshaCard, ...]
    beyond_intro: str
    remedies_intro: str
    remedies: tuple[tuple[str, tuple[str, ...]], ...]
    """By dosha that still stands; empty when none does."""
    no_remedies: str
    questions_intro: str
    questions: tuple[str, ...]
    methodology: tuple[tuple[str, str], ...]
    methodology_note: str
    disclaimer: str
    footer: str


def _points(value: float) -> str:
    return f"{value:g}"


def level(points: float, maximum: float) -> Level:
    share = points / maximum
    return "High" if share >= 0.75 else "Moderate" if share >= 0.5 else "Low"


def _joined(items: Sequence[str]) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


_STRONG = {Dignity.EXALTED: "exalted", Dignity.OWN: "in its own sign",
           Dignity.MOOLATRIKONA: "in its moolatrikona sign"}  # fmt: skip


def _placed(view: NatalView, graha: Graha) -> str:
    """ "Aquarius, 1st house, exalted": where a planet stands."""
    dignity = view.dignity_of(graha)
    notes = [_STRONG[dignity]] if dignity in _STRONG else []
    if dignity is Dignity.DEBILITATED:
        notes.append("debilitated")
    if graha is not Graha.SUN and view.is_combust(graha):
        notes.append("combust")
    house = ordinal(view.house_of(graha.value))
    return ", ".join((view.bodies[graha].sign.english, f"{house} house", *notes))


def _beyond(view: NatalView) -> tuple[tuple[tuple[str, str], ...], str]:
    lord = view.lord_of_house(7)
    rows = (
        ("7th house", f"{view.sign_of_house(7).english}, ruled by {lord.value}"),
        ("Planets in the 7th", _joined([g.value for g in view.occupants(7)] or ["None"])),
        (f"7th lord, {lord.value}", _placed(view, lord)),
        ("Venus", _placed(view, Graha.VENUS)),
        ("Jupiter", _placed(view, Graha.JUPITER)),
    )
    strong = []
    for graha in dict.fromkeys((lord, Graha.VENUS, Graha.JUPITER)):
        dignity = view.dignity_of(graha)
        why = _STRONG.get(dignity) if dignity else None
        if why is None and dignity is not Dignity.DEBILITATED:
            house = view.house_of(graha.value)
            why = f"in the {ordinal(house)} house" if house in (1, 4, 5, 7, 9, 10) else None
        if why:
            strong.append(f"{graha.value} is {why}")
    if not strong:
        return rows, (
            "None of these is in one of its strongest places, so this chart is worth reading in "
            "full with an astrologer."
        )
    return rows, f"In this chart's favour: {_joined(strong)}."


def _cards(result: Matching, names: tuple[str, str], axis: str) -> tuple[KootaCard, ...]:
    config = milan_config()
    cards = []
    for k in result.kootas:
        wording, grade = config.kootas[k.name], level(k.points, k.maximum)
        text = {"High": wording.high, "Moderate": wording.moderate, "Low": wording.low}[grade]
        if text is None:
            raise ValueError(f"milan.yaml: {k.name} has no {grade.lower()} text")
        cards.append(
            KootaCard(
                name=k.name,
                hindi=wording.hindi,
                area=wording.area,
                about=wording.about,
                groom=k.groom,
                bride=k.bride,
                points=f"{_points(k.points)} of {_points(k.maximum)}",
                share=round(100 * k.points / k.maximum),
                level=grade,
                text=text.format(
                    groom=k.groom, bride=k.bride, groom_name=names[0], bride_name=names[1],
                    axis=axis,
                ),
            )
        )  # fmt: skip
    return tuple(cards)


def _doshas(
    result: Matching, people: tuple[Person, Person], mangal: str, axis: str
) -> tuple[DoshaCard, ...]:
    config = milan_config()
    kootas: dict[str, Koota] = {k.name: k for k in result.kootas}
    cards = []
    for name, present, text in (
        ("Nadi", result.nadi_dosha, config.nadi_dosha),
        ("Bhakoot", result.bhakoot_dosha, config.bhakoot_dosha),
        ("Gana", result.gana_dosha, config.gana_dosha),
    ):
        reasons = tuple(
            e.reason[:1].upper() + e.reason[1:] for e in result.exceptions if e.dosha == name
        )
        k = kootas[name]
        absent = config.dosha_absent[name].format(groom=k.groom, bride=k.bride, axis=axis)
        cards.append(
            DoshaCard(
                name=name,
                status="Not present" if not present else "Cancelled" if reasons else "Present",
                text=text if present else absent,
                reasons=reasons,
            )
        )
    with_mangal = [p for p in people if p.mangal_dosha]
    set_aside = tuple(
        f"{p.name}: {row[1].removesuffix(': cancels it')}"
        for p in people
        for row in p.manglik.rows
        if row[0] == "Cancellation" and row[1] != "none" and "cancelled" in p.manglik.verdict
    )
    both = ("Both charts have it, and each balances the other",) if len(with_mangal) == 2 else ()
    cards.append(
        DoshaCard(
            name="Mangal",
            status="Present"
            if len(with_mangal) == 1
            else "Cancelled"
            if with_mangal or set_aside
            else "Not present",
            text=mangal,
            reasons=both + set_aside,
        )
    )
    return tuple(cards)


def _remedies(
    doshas: tuple[DoshaCard, ...], lords: tuple[Graha, Graha]
) -> tuple[tuple[str, tuple[str, ...]], ...]:
    named = _joined([g.value for g in dict.fromkeys(lords)])
    return tuple(
        (d.name, tuple(line.format(lords=named) for line in milan_config().remedies[d.name]))
        for d in doshas
        if d.status == "Present"
    )


def _summary(
    cards: tuple[KootaCard, ...], doshas: tuple[DoshaCard, ...], bride: str, groom: str
) -> tuple[str, ...]:
    """Two or three sentences: where the two charts agree, where they differ, which doshas stand."""
    lines = []
    if strong := [f"{c.area.lower()} ({c.name})" for c in reversed(cards) if c.level == "High"]:
        lines.append(f"{groom} and {bride} agree most in {_joined(strong[:4])}.")
    if weak := [f"{c.area.lower()} ({c.name})" for c in reversed(cards) if c.level == "Low"]:
        lines.append(f"They differ most in {_joined(weak)}.")
    standing = [d.name for d in doshas if d.status == "Present"]
    cancelled = [d.name for d in doshas if d.status == "Cancelled"]
    if standing:
        lines.append(
            f"{_joined(standing)} dosha is present; the dosha pages explain what it means."
        )
    if cancelled:
        lines.append(f"{_joined(cancelled)} dosha is set aside by a classical exception.")
    if not standing and not cancelled:
        lines.append("None of the four doshas is present.")
    return tuple(lines)


def _person(
    role: str,
    subject: ReportSubject,
    facts: ChartFacts,
    findings: Findings,
    style: ChartStyleChoice,
) -> Person:
    b, moon = facts.input, facts.planet_table.planets[Graha.MOON]
    view = NatalView.from_facts(facts)
    beyond, strengths = _beyond(view)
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
        manglik=manglik_check(view),
        beyond=beyond,
        strengths=strengths,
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
    his, hers = (
        MoonFacts.from_longitude(facts.planet_table.planets[Graha.MOON].longitude)
        for _subject, facts, _findings in (groom, bride)
    )
    result = match(his, hers)
    apart = sorted(((his.sign - hers.sign) % 12 + 1, (hers.sign - his.sign) % 12 + 1))
    axis = {1: "in the same sign", 7: "in opposite signs"}.get(
        apart[0], f"{apart[0]} and {apart[1]} signs from one another"
    )
    band = [b for b in config.bands if result.total >= b.start][-1]
    with_mangal = [p for p in people if p.mangal_dosha]
    mangal = (
        config.mangal.both if len(with_mangal) == 2
        else config.mangal.one.format(name=with_mangal[0].name) if with_mangal
        else config.mangal.none
    )  # fmt: skip
    cards = _cards(result, (people[0].name, people[1].name), axis)
    doshas = _doshas(result, people, mangal, axis)
    extended = extended_match(his.nakshatra, hers.nakshatra)
    rajju = config.rajju.present if extended.rajju_dosha else config.rajju.absent
    questions = [config.kootas[c.name].question for c in reversed(cards) if c.level != "High"]
    table = Table(
        title="The eight kootas",
        header=("Koota", "What it looks at", people[0].name, people[1].name, "Points"),
        rows=tuple(
            Row(
                cells=(
                    k.name,
                    config.kootas[k.name].about,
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
        total_share=round(100 * result.total / result.maximum),
        tier=band.tier,
        tier_hindi=band.hindi,
        band_label=band.label,
        band_text=band.text,
        summary=_summary(cards, doshas, people[1].name, people[0].name),
        cards=cards,
        doshas=doshas,
        extended_intro=config.extended_intro,
        extended=(
            DoshaCard(
                name="Rajju",
                status="Present" if extended.rajju_dosha else "Not present",
                text=rajju.format(groom=extended.groom_rajju, bride=extended.bride_rajju),
            ),
            DoshaCard(
                name="Vedha",
                status="Present" if extended.vedha_dosha else "Not present",
                text=config.vedha.present if extended.vedha_dosha else config.vedha.absent,
            ),
        ),
        beyond_intro=config.beyond_intro,
        remedies_intro=str(config.remedies["intro"]),
        remedies=_remedies(doshas, (sign_lord(his.sign), sign_lord(hers.sign))),
        no_remedies=str(config.remedies["none"]),
        questions_intro=config.questions_intro,
        questions=(*questions[:5], *config.common_questions),
        methodology=methodology(groom[1].profile),
        methodology_note=config.methodology_note.format(variant=result.variant),
        disclaimer=kundli_config.disclaimer,
        footer=f"Prepared {fmt.date(generated_at.date())}",
    )
