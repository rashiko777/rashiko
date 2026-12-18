"""Good times for a part of life (``good_times.yaml``): every Vimshottari antardasha ahead weighed
for career, marriage or wealth, with the reasons.

The weighing is a transparent tally of classical factors; each one that counts is listed:

- the antardasha lord (full weight) and the mahadasha lord (half): rules or occupies the area's
  main house 2, a supporting house 1; aspects the main house 1; is its significator (karaka) 1;
  forms a positive yoga for the area (or a Raja yoga or the like with the main house's lord) 1.5;
  exalted or in its own sign 0.5; debilitated, combust or in the 6th, 8th or 12th -0.5 each (the
  6th counts as a supporting house for career);
- the antardasha lord counted from the mahadasha lord: an angle or trine 0.5; the 6th, 8th or 12th
  -0.5;
- Jupiter's stays in the main house or aspecting it, for 60 days or more: 1;
- Saturn over the Moon (Sade Sati's peak) or in the 8th from it for most of the period: -0.5.

Rahu and Ketu rule no sign: they act for the lord of the sign they stand in.
"""

import datetime as dt
import re
from collections.abc import Iterable
from functools import cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.aspects import graha_aspected_signs
from jyotish_engine.chrono import julian_day_ut, utc_from_julian_day
from jyotish_engine.dignity import Dignity, sign_lord
from jyotish_engine.domain import Graha
from jyotish_engine.facts import ChartFacts
from jyotish_engine.transits import SignSpan, house_from
from jyotish_engine.vimshottari import DashaPeriod
from jyotish_interpret.chart import ChartView
from jyotish_interpret.findings import Finding
from jyotish_interpret.rules import Domain, Kind
from jyotish_server.reports import format as fmt
from jyotish_server.reports.chapters import ordinal, the

_FROZEN = ConfigDict(frozen=True, extra="forbid")
Grade = Literal["strong", "good", "quiet"]
YEAR = 365.25
JUPITER_DAYS = 60
_LORD_YOGAS = (
    "raja-kendra-trikona",
    "dhana-yoga",
    "yogakaraka",
    "neecha-bhanga-raja",
    "gajakesari",
    "malavya",
    "hamsa",
)
"""Yogas that lift whatever their planets rule: they also count for an area whose lord is in one."""
MONTHS_SHOWN = 3
_ANGLE_OR_TRINE = (1, 4, 5, 7, 9, 10)
_DUSTHANA = (6, 8, 12)
_HIGH = {Dignity.EXALTED: "exalted", Dignity.OWN: "in its own sign",
         Dignity.MOOLATRIKONA: "in its moolatrikona sign"}  # fmt: skip
_GRAHAS = re.compile("|".join(g.value for g in Graha))


class _Use(BaseModel):
    model_config = _FROZEN

    strong: str
    good: str


class _Least(BaseModel):
    """The least a period needs for its grade."""

    model_config = _FROZEN

    strong: float
    good: float


class TimedArea(BaseModel):
    model_config = _FROZEN

    key: str
    title: str
    noun: str
    main: tuple[int, ...]
    support: tuple[int, ...]
    karakas: tuple[Graha, ...]
    domain: Domain
    grades: _Least
    from_age: int
    use: _Use


class _Texts(BaseModel):
    model_config = _FROZEN

    intro: str
    grades: dict[Grade, str]
    areas: tuple[TimedArea, ...]
    quiet_note: str
    young_note: str
    not_advice: str


@cache
def good_times_texts() -> _Texts:
    path = Path(__file__).parent / "good_times.yaml"
    return _Texts.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


class GoodPeriod(BaseModel):
    """One antardasha, weighed."""

    model_config = _FROZEN

    title: str
    dates: str
    grade: Grade
    label: str
    score: float
    reasons: tuple[str, ...]
    cautions: tuple[str, ...]
    use: str | None
    jupiter: str | None
    """When Jupiter supports the area within the period."""
    months: tuple[str, ...]
    """The shorter periods (pratyantardashas) that stand out."""
    running: bool


class GoodTimes(BaseModel):
    """The periods ahead for one part of life."""

    model_config = _FROZEN

    key: str
    title: str
    headline: str
    yogas: tuple[tuple[str, str], ...]
    """(the yoga, the planets whose periods bring it forward)"""
    periods: tuple[GoodPeriod, ...]
    years: int
    quiet_note: str
    young_note: str | None
    not_advice: str


def yoga_planets(finding: Finding) -> tuple[Graha, ...]:
    """The planets that form a yoga, from the evidence it fired on."""
    text = " ".join(finding.evidence).replace("from the Moon", "")
    return tuple(dict.fromkeys(Graha(name) for name in _GRAHAS.findall(text)))


def _listed(items: Iterable[str]) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


class _Weigher:
    def __init__(
        self, facts: ChartFacts, view: ChartView, area: TimedArea, findings: Iterable[Finding]
    ) -> None:
        self.facts, self.view, self.area = facts, view, area
        main_lords = {view.lord_of_house(h) for h in area.main}
        self.yogas = [
            (f.name, yoga_planets(f))
            for f in findings
            if f.kind is Kind.YOGA
            and f.effect.polarity == "positive"
            and (
                area.domain in f.effect.domains
                or (f.rule_id in _LORD_YOGAS and main_lords & set(yoga_planets(f)))
            )
        ]
        self._cache: dict[Graha, tuple[float, list[str], list[str]]] = {}

    def lord(self, g: Graha) -> tuple[float, list[str], list[str]]:
        """What a period's lord brings to the area: (points, reasons, cautions)."""
        if g not in self._cache:
            self._cache[g] = self._weigh(g)
        return self._cache[g]

    def _weigh(self, g: Graha) -> tuple[float, list[str], list[str]]:
        view, area = self.view, self.area
        score, why, care = 0.0, [], []
        house = view.house_of(g.value)
        node = g in (Graha.RAHU, Graha.KETU)
        acting = sign_lord(view.bodies[g].sign) if node else g
        ruled = view.lords_of(acting)
        name = _cap(the(g))
        verb = f"acts for {the(acting)}, which rules" if node else "rules"
        if main := [h for h in ruled if h in area.main]:
            score += 2
            why.append(f"{name} {verb} your {_listed(map(ordinal, main))} house")
        elif helpers := [h for h in ruled if h in area.support]:
            score += 1
            why.append(f"{name} {verb} your {_listed(map(ordinal, helpers))} house")
        if house in area.main:
            score += 2
            why.append(f"{name} stands in your {ordinal(house)} house")
        elif house in area.support:
            score += 1
            why.append(f"{name} stands in your {ordinal(house)} house")
        seen = [h for h in area.main if h != house and view.aspects(g, view.sign_of_house(h))]
        if seen:
            score += 1
            why.append(f"{name} aspects your {_listed(map(ordinal, seen))} house")
        if g in area.karakas:
            score += 1
            why.append(f"{name} is a natural significator of {area.noun}")
        if formed := [n for n, planets in self.yogas if g in planets]:
            score += 1.5
            why.append(f"{name} helps form {_listed(formed)}, which its periods bring forward")
        if not why:
            return 0.0, [], []  # strength alone does not make it a period of this area
        dignity = view.dignity_of(g)
        if dignity in _HIGH:
            score += 0.5
            why.append(f"{name} is strong, {_HIGH[dignity]}")
        elif dignity is Dignity.DEBILITATED:
            score -= 0.5
            care.append(f"{name} is debilitated, so results take more effort")
        if self.facts.combust.get(g):
            score -= 0.5
            care.append(f"{name} is combust, too close to the Sun to act freely")
        if house in _DUSTHANA and house not in area.support:
            score -= 0.5
            care.append(f"{name} stands in the {ordinal(house)} house, so expect some delay")
        return score, why, care

    def together(self, maha: Graha, antar: Graha) -> tuple[float, str | None, str | None]:
        if maha is antar:
            return 0.0, None, None
        apart = self.view.house_of(antar.value, counted_from=maha.value)
        who = (
            f"{_cap(the(antar))} joins {the(maha)}"
            if apart == 1
            else f"{_cap(the(antar))} is {ordinal(apart)} from {the(maha)}"
        )
        if apart in _ANGLE_OR_TRINE:
            return 0.5, f"{who}, so the two lords work together", None
        if apart in _DUSTHANA:
            return -0.5, None, f"{who}, so the two lords pull in different directions"
        return 0.0, None, None


def _overlap(a: float, b: float, span: SignSpan) -> float:
    return min(b, span.end_jd) - max(a, span.start_jd)


def _merged(stays: list[tuple[float, float]]) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for lo, hi in sorted(stays):
        if out and lo - out[-1][1] < 1:
            out[-1] = (out[-1][0], max(hi, out[-1][1]))
        else:
            out.append((lo, hi))
    return out


def _jupiter(weigher: _Weigher, lo: float, hi: float) -> list[tuple[float, float]]:
    """Jupiter's stays within a period that touch the area's main house (by place or aspect)."""
    transits, view = weigher.facts.transits, weigher.view
    if transits is None:
        return []
    main = {view.sign_of_house(h) for h in weigher.area.main}
    stays = [
        (max(lo, s.start_jd), min(hi, s.end_jd))
        for s in transits.spans[Graha.JUPITER]
        if _overlap(lo, hi, s) > 0 and main & {s.sign, *graha_aspected_signs(Graha.JUPITER, s.sign)}
    ]
    return [(a, b) for a, b in _merged(stays) if b - a >= JUPITER_DAYS]


def _saturn(facts: ChartFacts, lo: float, hi: float) -> str | None:
    transits = facts.transits
    if transits is None:
        return None
    for house, what in ((1, "at the peak of Sade Sati"), (8, "8th from your Moon")):
        days = sum(
            max(0.0, _overlap(lo, hi, s))
            for s in transits.spans[Graha.SATURN]
            if house_from(s.sign, transits.moon_sign) == house
        )
        if days > (hi - lo) / 2:
            return f"Saturn is {what} for most of it: go steadily and avoid haste"
    return None


def good_times(
    facts: ChartFacts,
    findings: Iterable[Finding],
    key: str,
    zone: dt.tzinfo,
    now: dt.datetime,
    years: int = 15,
) -> GoodTimes:
    """The periods of the next ``years`` for one area. Needs the birth time (for the houses)."""
    texts = good_times_texts()
    area = next(a for a in texts.areas if a.key == key)
    view = ChartView.from_facts(facts)
    weigher = _Weigher(facts, view, area, findings)
    today = julian_day_ut(now)
    of_age = facts.birth.jd_ut + area.from_age * YEAR
    start = max(today, of_age)
    end = start + years * YEAR

    def day(jd: float) -> str:
        return fmt.date(utc_from_julian_day(jd).astimezone(zone).date())

    def months(antar: DashaPeriod, lo: float, hi: float) -> tuple[str, ...]:
        support = _jupiter(weigher, lo, hi)
        ranked = []
        for p in facts.vimshottari.pratyantardashas:
            a, b = max(p.start_jd, lo), min(p.end_jd, hi)
            if p.path[:2] != antar.path or b - a < 7:
                continue
            points, why, _care = weigher.lord(p.lord)
            if any(x < b and y > a for x, y in support):
                points += 1
            if points >= 2 and why:
                ranked.append((-points, a, f"{day(a)} to {day(b)} ({p.lord.value})"))
        best = sorted(ranked)[:MONTHS_SHOWN]
        return tuple(text for _points, _a, text in sorted(best, key=lambda m: m[1]))

    periods = []
    for antar in facts.vimshottari.antardashas:
        lo, hi = max(antar.start_jd, start), min(antar.end_jd, end)
        if hi - lo < 15:
            continue
        maha = antar.path[0]
        score, why, care = weigher.lord(antar.lord)
        reasons, cautions = list(why), list(care)
        if maha is not antar.lord:
            points, maha_why, maha_care = weigher.lord(maha)
            score += points / 2
            reasons += maha_why
            cautions += maha_care
        points, good, bad = weigher.together(maha, antar.lord)
        linked = bool(reasons)
        if linked:
            score += points
            reasons += [good] if good else []
            cautions += [bad] if bad else []
        stays = _jupiter(weigher, lo, hi)
        if stays:
            score += 1
        if saturn := _saturn(facts, lo, hi):
            score -= 0.5
            cautions.append(saturn)
        grade: Grade = (
            "strong" if linked and score >= area.grades.strong
            else "good" if linked and score >= area.grades.good
            else "quiet"
        )  # fmt: skip
        touched = _listed(map(ordinal, area.main))
        periods.append(
            GoodPeriod(
                title=f"{maha.value} mahadasha, {antar.lord.value} antardasha",
                dates=f"{day(lo)} to {day(hi)}",
                grade=grade,
                label=texts.grades[grade],
                score=score,
                reasons=tuple(dict.fromkeys(reasons)),
                cautions=tuple(dict.fromkeys(cautions)),
                use=getattr(area.use, grade) if grade != "quiet" else None,
                jupiter=(
                    f"Jupiter in transit supports your {touched} "
                    f"house{'s' if len(area.main) > 1 else ''} "
                    + _listed(f"from {day(a)} to {day(b)}" for a, b in stays)
                )
                if stays
                else None,
                months=months(antar, lo, hi) if grade != "quiet" else (),
                running=antar.start_jd <= today < antar.end_jd,
            )
        )
    return GoodTimes(
        key=area.key,
        title=area.title,
        headline=_headline(periods, area),
        yogas=tuple((name, _listed(g.value for g in planets)) for name, planets in weigher.yogas
                    if planets),
        periods=tuple(periods),
        years=years,
        quiet_note=texts.quiet_note,
        young_note=texts.young_note.format(age=area.from_age) if of_age > today else None,
        not_advice=texts.not_advice,
    )  # fmt: skip


def _headline(periods: list[GoodPeriod], area: TimedArea) -> str:
    """The answer first: the best period, and whether now is a good time."""
    if not periods:
        return "No period falls in these years."
    best = max(periods, key=lambda p: p.score)
    now = next((p for p in periods if p.running), None)
    if best.grade == "quiet":
        return (
            f"No period of these years stands out for {area.noun}; progress comes through steady "
            f"effort. The most supportive is {best.dates} ({best.title})."
        )
    if best.running:
        return f"The best of these periods for {area.noun} is running now: {best.dates}."
    text = f"The best of these periods for {area.noun} is {best.dates} ({best.title})."
    if now is not None and now.grade != "quiet":
        text += f" The period running now is {now.label.lower()} too."
    return text
