"""Life Report: the Kundli plus interpretation findings, grouped by life area (Phase 4)."""

import datetime as dt
import re
from collections.abc import Mapping
from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.domain import Graha
from jyotish_engine.facts import LAGNA, ChartFacts
from jyotish_interpret.chart import ChartView
from jyotish_interpret.findings import Finding, Findings
from jyotish_interpret.rules import Domain, Kind
from jyotish_server.reports.chapters import (
    Chapter,
    HouseScore,
    Passage,
    build_chapters,
    house_scores,
    passage,
    varga_chapters,
)
from jyotish_server.reports.chart_readings import chart_readings
from jyotish_server.reports.citations import public_citation
from jyotish_server.reports.config import FocusConfig, KundliConfig
from jyotish_server.reports.context import (
    ChartStyleChoice,
    KundliContext,
    ReportSubject,
    _display_zone,
    build_kundli_context,
)
from jyotish_server.reports.focus import focus_chapters, focus_kundli
from jyotish_server.reports.good_times import GoodTimes, good_times, good_times_texts
from jyotish_server.reports.life_areas import life_area_chapters
from jyotish_server.reports.numerology import numerology_chapter
from jyotish_server.reports.story import OTHER_AREAS, Story, tell, tell_area
from jyotish_server.reports.tables import Row, Table
from jyotish_server.reports.transit_report import (
    remedies_chapter,
    remedy_reasons,
    transit_chapter,
)

_FROZEN = ConfigDict(frozen=True, extra="forbid")
_HOUSE_ID = re.compile(r"^([a-z]+)-in-house-(\d+)$")
_LORD_ID = re.compile(r"^lord-(\d+)-in-house-(\d+)$")
_NAKSHATRA_ID = re.compile(r"^([a-z]+)-in-nakshatra-[a-z-]+$")
YOUNG_HOUSES = {2: Domain("wealth"), 7: Domain("relationships"), 10: Domain("career")}
"""For a young person: the houses whose chapters carry the life-area note on adult matters."""
_GRAHA_ORDER = {g.value.lower(): i for i, g in enumerate(Graha)}
_SIGN_ID = re.compile(
    r"^(sun|mars|mercury|jupiter|venus|saturn|rahu|ketu)-in-"
    r"(aries|taurus|gemini|cancer|leo|virgo|libra|scorpio|sagittarius|capricorn|aquarius|pisces)$"
)


class SectionSpec(BaseModel):
    model_config = _FROZEN

    domain: Domain
    title: str
    intro: str


class YoungConfig(BaseModel):
    model_config = _FROZEN

    below_age: int
    note: str
    """``{age}`` is replaced by the age, e.g. "nine years old"."""
    first: tuple[Domain, ...]
    """These sections come first, in this order; the rest keep theirs."""
    section_notes: dict[Domain, str]


class LifeConfig(BaseModel):
    model_config = _FROZEN

    title: str
    introduction: str
    sections: tuple[SectionSpec, ...]
    young: YoungConfig


@cache
def life_config() -> LifeConfig:
    data = yaml.safe_load((Path(__file__).parent / "life_report.yaml").read_text(encoding="utf-8"))
    config = LifeConfig.model_validate(data)
    if sorted(s.domain for s in config.sections) != sorted(Domain):
        raise ValueError("life_report.yaml must have exactly one section per life area")
    return config


class Section(BaseModel):
    model_config = _FROZEN

    title: str
    intro: str
    passages: tuple[Passage, ...]


class LifeContext(BaseModel):
    model_config = _FROZEN

    kundli: KundliContext
    title: str
    introduction: str
    young_note: str | None = None
    """For a chart of someone still young: how to read the adult areas."""
    chapters: tuple[Chapter, ...] = ()
    sections: tuple[Section, ...]
    """Readings no chapter took, by life area."""
    appendix: Table
    rule_set_version: str
    good_times: tuple[GoodTimes, ...] = ()
    """The favourable periods ahead, by part of life."""
    good_times_intro: str = ""
    stories: tuple[Story, ...] = ()
    """The plain answer for each part of life in ``good_times``, in the same order."""
    other_stories: tuple[Story, ...] = ()
    """Health, studies, children, home and luck, told the same way, for the whole-life reports."""
    house_scores: tuple[HouseScore, ...] = ()
    """The twelve houses' points, at the head of the houses part."""
    abouts: dict[str, str] = {}
    """What each part of a focused report holds, by its title."""


def _order(finding: Finding) -> tuple[int, int, int, int, str]:
    """Combinations first; then Lagna, Moon sign, nakshatra, then houses 1-12 in planet order."""
    if finding.kind is not Kind.PLACEMENT:
        return (
            0,
            {"strong": 0, "medium": 1, "weak": 2}[finding.effect.strength],
            0,
            0,
            finding.name,
        )
    rid = finding.rule_id
    if rid.startswith("lagna-"):
        return (1, 0, 0, 0, rid)
    if rid.startswith("moon-sign-"):
        return (1, 1, 0, 0, rid)
    if rid.startswith("moon-nakshatra-"):
        return (1, 2, 0, 0, rid)
    if match := _SIGN_ID.match(rid):  # planets in signs, in planet order
        return (1, 3, _GRAHA_ORDER.get(match[1], 99), 0, rid)
    if match := _NAKSHATRA_ID.match(rid):  # then the same planet's nakshatra
        return (1, 3, _GRAHA_ORDER.get(match[1], 99), 1, rid)
    if match := _HOUSE_ID.match(rid):
        return (1, 4, int(match[2]), _GRAHA_ORDER.get(match[1], 99), rid)
    if match := _LORD_ID.match(rid):
        return (1, 5, int(match[1]), int(match[2]), rid)
    return (1, 6, 0, 0, rid)


def age_on(birth: dt.date, day: dt.date) -> int:
    return day.year - birth.year - ((day.month, day.day) < (birth.month, birth.day))


def _age_words(age: int) -> str:
    if age < 1:
        return "less than a year old"
    return f"{age} year{'s' if age > 1 else ''} old"


def interpretation_scope(division: int) -> str:
    """Whether and where the readings interpret divisional chart D``division``."""
    where = []
    if division in chart_readings().vargas:
        where.append("its own chapter under “Your divisional charts”")
    if not where:
        return (
            "Interpretation: none. Rashiko has no interpretation method for this chart yet; "
            "it is shown for reference and for your astrologer."
        )
    return f"Interpretation: read in this report, in {' and in '.join(where)}."


def _focused(
    chapters: list[Chapter],
    facts: ChartFacts,
    focus: FocusConfig,
    now: dt.datetime,
    texts: Mapping[str, str] | None,
    subject: ReportSubject,
    findings: tuple[Finding, ...],
) -> list[Chapter]:
    """The chapters a focused report keeps, then its transit chapters and remedies."""
    if focus.parts:
        return focus_chapters(
            chapters, facts, focus, findings, lagna_known=not subject.time_unknown
        )
    kept = [c for c in chapters if focus.chapters is None or c.key in focus.chapters]
    zone = _display_zone(facts)
    lagna_known = not subject.time_unknown
    start = now.astimezone(zone).date()
    end = focus.transit_until or start + dt.timedelta(days=round(focus.transit_years * 365.25))
    kept += [
        transit_chapter(facts, g, start, end, zone, texts=texts, lagna_known=lagna_known)
        for g in focus.transits
    ]
    if focus.remedies:
        view = ChartView.from_facts(facts)
        kept.append(remedies_chapter(remedy_reasons(facts, view, now, zone, lagna_known)))
    return kept


ALL_AREAS = ("career", "marriage", "wealth")


def _times(
    facts: ChartFacts,
    findings: Findings,
    focus: FocusConfig | None,
    now: dt.datetime,
    *,
    known: bool,
) -> tuple[GoodTimes, ...]:
    """The good times a report lists: all three areas, or a focused report's own."""
    if not known:  # they rest on the houses
        return ()
    if focus is None:
        areas: tuple[str, ...] = ALL_AREAS
        years = 15
    else:
        areas, years = focus.good_times, focus.good_times_years
    zone = _display_zone(facts)
    return tuple(good_times(facts, findings.findings, k, zone, now, years) for k in areas)


def build_life_context(
    facts: ChartFacts,
    subject: ReportSubject,
    findings: Findings,
    kundli_config: KundliConfig,
    *,
    chart_style: ChartStyleChoice,
    generated_at: dt.datetime,
    title: str | None = None,
    period_texts: Mapping[str, str] | None = None,
    focus: FocusConfig | None = None,
) -> LifeContext:
    """The Kundli (as ``kundli_config`` lays it out) followed by the readings. The Brihat
    Kundli is this with every calculation page (``brihat_config()``) and its own title."""
    config = life_config()
    title = title or config.title
    kundli = build_kundli_context(
        facts,
        subject,
        kundli_config,
        chart_style=chart_style,
        generated_at=generated_at,
        period_texts=period_texts,
    )
    age = age_on(facts.input.local_date, generated_at.date())
    young = config.young if age < config.young.below_age else None
    house_notes = (
        {h: young.section_notes[d] for h, d in YOUNG_HOUSES.items() if d in young.section_notes}
        if young
        else {}
    )
    # Each finding appears once: in its chapter, or else under its first (primary) life area.
    chapters, rest = build_chapters(
        facts, findings.findings, lagna_known=not subject.time_unknown, house_notes=house_notes
    )
    if not subject.time_unknown:  # the life areas and divisional charts need the exact time
        chapters += life_area_chapters(facts, _display_zone(facts), generated_at)
        scoped = tuple(
            view.model_copy(update={"scope": interpretation_scope(spec.division)})
            for spec, view in zip(
                kundli_config.divisional_charts, kundli.divisional_charts, strict=True
            )
        )
        kundli = kundli.model_copy(update={"divisional_charts": scoped})
        chart_specs = (*kundli_config.charts, *kundli_config.divisional_charts)
        drawn = (*kundli.charts, *kundli.divisional_charts)
        svgs = {
            s.division: v.svgs
            for s, v in zip(chart_specs, drawn, strict=True)
            if s.reference == LAGNA and s.division > 1
        }
        chapters += varga_chapters(facts, sorted(svgs), svgs)  # only divisions with readings
    chapters.append(numerology_chapter(subject.name, facts.input.local_date))
    if focus is not None:  # a report on part of life: only its chapters and readings
        chapters = _focused(
            chapters, facts, focus, generated_at, period_texts, subject, findings.findings
        )
        config = config.model_copy(
            update={
                "sections": tuple(
                    s for s in config.sections if focus.domains is None or s.domain in focus.domains
                ),
                "introduction": focus.introduction,
            }
        )
    times = _times(facts, findings, focus, generated_at, known=not subject.time_unknown)
    stories = tuple(tell(facts, findings.findings, t) for t in times)
    others: tuple[Story, ...] = ()
    if stories and not (focus is not None and focus.parts):  # told plainly instead of weighed
        zone = _display_zone(facts)
        others = tuple(
            tell_area(facts, findings.findings, k, zone, generated_at) for k in OTHER_AREAS
        )
        chapters = [c for c in chapters if not c.key.startswith("area-")]
    if focus is not None and focus.parts:
        rest = []  # what no chapter took is about the rest of life
        kundli = focus_kundli(kundli, times, stories)
    by_domain: dict[Domain, list[Finding]] = {s.domain: [] for s in config.sections}
    for finding in rest:
        if finding.effect.domains[0] in by_domain:
            by_domain[finding.effect.domains[0]].append(finding)
    specs = list(config.sections)
    if young:
        first = [s for d in young.first for s in specs if s.domain == d]
        specs = first + [s for s in specs if s not in first]
    sections = tuple(
        Section(
            title=spec.title,
            intro=" ".join(
                filter(None, (young.section_notes.get(spec.domain) if young else None, spec.intro))
            ),
            passages=tuple(passage(f) for f in sorted(by_domain[spec.domain], key=_order)),
        )
        for spec in specs
        if by_domain[spec.domain]
    )
    # A focused report cites only the readings it prints.
    shown = {p.heading for c in chapters for p in c.passages}
    shown |= {p.heading for s in sections for p in s.passages}
    appendix = Table(
        title="Sources",
        header=("Reading", "Classical source"),
        rows=tuple(
            Row(cells=(f.name, public_citation(f.source)))
            for f in sorted(findings.findings, key=_order)
            if focus is None or f.name in shown
        ),
    )
    return LifeContext(
        kundli=kundli.model_copy(update={"title": title}),
        title=title,
        introduction=config.introduction,
        young_note=young.note.format(age=_age_words(age)) if young else None,
        chapters=tuple(chapters),
        sections=sections,
        appendix=appendix,
        rule_set_version=findings.rule_set_version,
        good_times=times,
        good_times_intro=good_times_texts().intro if times else "",
        stories=stories,
        other_stories=others,
        house_scores=house_scores(facts) if any(c.key == "house-1" for c in chapters) else (),
        abouts={p.title: p.about for p in focus.parts} if focus else {},
    )
