"""A report on one part of life (career, marriage, wealth): from the whole reading, only what
speaks to it. Chapters are arranged in the report's own parts; each reading keeps its paragraph for
this part of life; aspects, yogas and intros are narrowed to it (``parts`` in
``focused_reports.yaml``)."""

import re
from collections.abc import Iterable

from jyotish_engine.domain import Graha
from jyotish_engine.facts import ChartFacts
from jyotish_interpret.chart import ChartView
from jyotish_interpret.findings import Finding
from jyotish_interpret.rules import Kind
from jyotish_server.reports.chapters import LABELS, Chapter, Passage, ordinal, the
from jyotish_server.reports.chart_readings import aspect_text, chart_readings
from jyotish_server.reports.config import FocusConfig
from jyotish_server.reports.context import KundliContext
from jyotish_server.reports.good_times import GoodTimes

_LORD_KEY = re.compile(r"^lord-(\d+)$")
_LORD_OF = re.compile(r"^Lord of the (\d+)", re.IGNORECASE)
_KEPT_FACTS = ("Sign", "House", "Dignity", "Rules", "Combust", "Motion", "In the same sign",
               "Lord", "Planets in it", "Aspected by", "Ashtakavarga")  # fmt: skip
_GENERAL = ("deity, symbol and pada", "When it comes into focus", "for your Lagna")
"""Composed passages that say nothing of one part of life (or that "Good times" says better)."""


def _own(paragraph: str, label: str) -> str | None:
    """The paragraph without its label, if the label is this report's."""
    prefix = f"{label}: "
    return paragraph.removeprefix(prefix) if paragraph.startswith(prefix) else None


def _labelled(paragraph: str) -> bool:
    return paragraph.startswith(tuple(f"{name}: " for name in LABELS))


def narrow(passage: Passage, label: str, *, whole: bool = False) -> Passage | None:
    """The passage with only this part of life: its labelled paragraph, after the opening if
    ``whole``. None when it has paragraphs for other parts of life but not for this one."""
    if not any(map(_labelled, passage.paragraphs)):
        # Our own chapters (houses, divisional charts) and yogas are narrowed by the caller; any
        # other reading without labels is about the whole person.
        return passage if passage.composed or passage.kind is not Kind.PLACEMENT else None
    own = [text for p in passage.paragraphs if (text := _own(p, label))]
    if not own:
        return None
    opening = [p for p in passage.paragraphs if not _labelled(p)] if whole else []
    return passage.model_copy(update={"paragraphs": (*opening, *own)})


def _on_topic(paragraph: str, focus: FocusConfig) -> str:
    """A composed sentence names everything a house stands for: keep what matters here."""
    general = chart_readings().house_topics
    for house, topics in focus.topics.items():
        paragraph = paragraph.replace(
            f"{ordinal(house)} house, {general[house]} are", f"{ordinal(house)} house, {topics} are"
        ).replace(f" to {general[house]}.", f" to {topics}.")
    return paragraph.replace(
        "the periods listed below are when", "its periods (see Good times ahead) are when"
    ).replace("in the periods listed below", "in its periods (see Good times ahead)")


def _aspects(chapter: Chapter, view: ChartView, focus: FocusConfig) -> Passage | None:
    g = Graha(chapter.key.removeprefix("planet-"))
    houses = [h for h in focus.houses if view.aspects(g, view.sign_of_house(h))]
    if not houses:
        return None
    heading = next(p.heading for p in chapter.passages if p.heading.endswith("its aspects"))
    return Passage(
        heading=heading,
        kind=Kind.PLACEMENT,
        label=None,
        paragraphs=tuple(_on_topic(aspect_text(g, h), focus) for h in houses),
        composed=True,
    )


def _narrowed(
    chapter: Chapter, view: ChartView, focus: FocusConfig, yogas: set[str], group: str
) -> Chapter | None:
    """One chapter for this report, or None if nothing in it speaks to this part of life."""
    label = focus.label or ""
    passages: list[Passage] = []
    for p in chapter.passages:
        if p.composed and p.heading.endswith(_GENERAL):
            continue
        if p.composed and p.heading.endswith("its aspects"):
            kept = _aspects(chapter, view, focus)
        elif chapter.key in ("yogas", "doshas"):
            kept = narrow(p, label, whole=True) if p.heading in yogas else None
        else:
            main = chapter.key in {f"house-{h}" for h in focus.main_houses}
            kept = narrow(p, label, whole=main)
        if kept is not None:
            on_topic = tuple(_on_topic(t, focus) for t in kept.paragraphs)
            passages.append(kept.model_copy(update={"paragraphs": on_topic}))
    if not passages:
        return None
    facts = chapter.facts
    if chapter.key.startswith(("planet-", "house-")):
        facts = tuple(row for row in facts if row[0] in _KEPT_FACTS)
    return chapter.model_copy(
        update={
            "passages": tuple(passages),
            "facts": facts,
            "group": group,
            "intro": focus.intros.get(chapter.key, chapter.intro),
        }
    )


def focus_chapters(
    chapters: Iterable[Chapter],
    facts: ChartFacts,
    focus: FocusConfig,
    findings: Iterable[Finding],
    *,
    lagna_known: bool = True,
) -> list[Chapter]:
    view = ChartView.from_facts(facts)
    by_key = {c.key: c for c in chapters}
    domains = set(focus.domains or ())
    yogas = {f.name for f in findings if domains & set(f.effect.domains)}
    done: set[str] = set()
    out: list[Chapter] = []
    for part in focus.parts:
        for wanted in part.chapters:
            ruler = _LORD_KEY.match(wanted)
            if ruler and not lagna_known:
                continue  # which planet rules a house depends on the birth time
            lord = view.lord_of_house(int(ruler[1])) if ruler else None
            key = f"planet-{lord.value}" if lord else wanted
            if key in done or key not in by_key:
                continue
            done.add(key)
            chapter = _narrowed(by_key[key], view, focus, yogas, part.title)
            if chapter is None:
                continue
            if lord and ruler and key not in focus.intros:
                house = int(ruler[1])
                where = ordinal(view.house_of(lord.value))
                chapter = chapter.model_copy(
                    update={
                        "intro": f"In your chart {the(lord)} rules the {ordinal(house)} house and "
                        f"stands in the {where}, so it speaks for this part of your life more "
                        "than any other planet."
                    }
                )
            out.append(chapter)
    return out


def focus_glance(
    kundli: KundliContext, facts: ChartFacts, times: tuple[GoodTimes, ...], house: int | None
) -> tuple[tuple[str, str, str], ...]:
    """The opening cards: who you are in brief, then this part of life and its best period."""
    keep = ("Lagna (rising sign)", "Moon sign (rashi)", "Birth nakshatra", "Manglik")
    rows = [r for r in kundli.glance if r[0] in keep]
    if kundli.current_dasha:
        rows.append(
            ("Running dasha", kundli.current_dasha, "The planetary period shaping these years.")
        )
    if house is None:  # the birth time is not known, so neither are the houses
        return tuple(rows)
    view = ChartView.from_facts(facts)
    lord = view.lord_of_house(house)
    where = ordinal(view.house_of(lord.value))
    rows.append(
        (
            f"Your {ordinal(house)} house",
            view.sign_of_house(house).english,
            f"Ruled by {the(lord)}, which stands in your {where} house.",
        )
    )
    rows += [
        ("Good times ahead", t.headline, "See the good times, with the reasons.") for t in times
    ]
    return tuple(rows)


def focus_kundli(
    kundli: KundliContext, facts: ChartFacts, times: tuple[GoodTimes, ...], house: int | None
) -> KundliContext:
    """The Kundli pages without the tables that belong to the whole life."""
    return kundli.model_copy(
        update={
            "glance": focus_glance(kundli, facts, times, house),
            "bhavas": None,
            "ashtakavarga": None,
            "vargas": None,
        }
    )
