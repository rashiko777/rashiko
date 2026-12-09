"""Yogini dasha readings: each main period from birth, read from its Yogini and from where its
planet sits in the chart; and the sub-periods of the period running now (``yogini.yaml``)."""

import datetime as dt
from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.domain import Graha
from jyotish_engine.facts import ChartFacts
from jyotish_engine.yogini import YoginiPeriod
from jyotish_interpret.chart import ChartView
from jyotish_server.reports import format as fmt
from jyotish_server.reports.chart_readings import chart_readings, ordinal

_FROZEN = ConfigDict(frozen=True, extra="forbid")
MAX_AGE = 90.0
"""Main periods starting after this age are left out."""


class YoginiTexts(BaseModel):
    model_config = _FROZEN

    intro: str
    yoginis: dict[str, str]


@cache
def yogini_texts() -> YoginiTexts:
    path = Path(__file__).parent / "yogini.yaml"
    return YoginiTexts.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


class YoginiReading(BaseModel):
    model_config = _FROZEN

    heading: str
    dates: str
    paragraphs: tuple[str, ...]
    running: bool


class YoginiReadings(BaseModel):
    model_config = _FROZEN

    intro: str
    periods: tuple[YoginiReading, ...]


def _cap(text: str) -> str:
    return text[0].upper() + text[1:]


def _the(g: Graha) -> str:
    return f"the {g.value}" if g in (Graha.SUN, Graha.MOON) else g.value


def _placement(view: ChartView, facts: ChartFacts, g: Graha, lagna_known: bool) -> str:
    topics = chart_readings().house_topics
    row = facts.planet_table.planets[g]
    if not lagna_known:
        return f"In your chart {_the(g)} is in {row.rashi.english}."
    text = (
        f"In your chart {_the(g)} is in the {ordinal(row.house)} house ({row.rashi.english}), so "
        f"the period brings forward {topics[row.house]}"
    )
    ruled = view.lords_of(g)
    if ruled:
        names = " and ".join(ordinal(h) for h in ruled)
        plural = "s" if len(ruled) > 1 else ""
        text += f", together with the matters of the {names} house{plural} it rules"
    return text + "."


def _stage(age: float) -> str:
    if age < 12:
        return "in childhood these themes show mostly through family, health and schooling"
    if age < 25:
        return "at this age they show through studies, friendships and first steps in the world"
    if age < 60:
        return "at this age they show through work, family and money"
    return "at this age they show through health, family and the inner life"


def _dates(p: YoginiPeriod, zone: dt.tzinfo) -> str:
    begin = "birth" if p.start_years <= 0 else fmt.date(p.start.astimezone(zone).date())
    end = fmt.date(p.end.astimezone(zone).date())
    age = f"age {max(0, int(p.start_years))} to {int(p.end_years)}"
    return f"{begin} to {end} ({age})"


def yogini_readings(
    facts: ChartFacts, zone: dt.tzinfo, now: dt.datetime, *, lagna_known: bool = True
) -> YoginiReadings | None:
    if facts.yogini is None:
        return None
    texts = yogini_texts()
    view = ChartView.from_facts(facts)
    periods = []
    first_seen: dict[str, str] = {}
    for maha in facts.yogini.mahadashas:
        if maha.end_years <= 0 or maha.start_years > MAX_AGE:
            continue
        running = maha.start <= now < maha.end
        age = max(0.0, maha.start_years)
        if maha.name in first_seen:
            paragraphs = [
                f"{maha.name} returns. Its nature and the placement of {_the(maha.lord)} are as "
                f"described for its period from {first_seen[maha.name]}; {_stage(age)}."
            ]
        else:
            first_seen[maha.name] = fmt.date(maha.start.astimezone(zone).date())
            paragraphs = [
                " ".join(texts.yoginis[maha.name].split()),
                _placement(view, facts, maha.lord, lagna_known),
                _cap(_stage(age)) + ".",
            ]
        if running:
            subs = [
                a
                for a in facts.yogini.antardashas
                if a.path[0] == maha.name and maha.start_jd <= a.start_jd < maha.end_jd
            ]
            for sub in subs:
                row = facts.planet_table.planets[sub.lord]
                where = (
                    f"{_the(sub.lord)} in your {ordinal(row.house)} house brings "
                    f"{chart_readings().house_topics[row.house]} into focus"
                    if lagna_known
                    else f"{_the(sub.lord)} in {row.rashi.english} colours it"
                )
                paragraphs.append(
                    f"Sub-period {sub.name} ({sub.lord.value}), "
                    f"{fmt.date(sub.start.astimezone(zone).date())} to "
                    f"{fmt.date(sub.end.astimezone(zone).date())}: {where}."
                )
        periods.append(
            YoginiReading(
                heading=f"{maha.name} ({maha.lord.value})",
                dates=_dates(maha, zone),
                paragraphs=tuple(paragraphs),
                running=running,
            )
        )
    return YoginiReadings(intro=" ".join(texts.intro.split()), periods=tuple(periods))
