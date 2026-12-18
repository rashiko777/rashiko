"""Good times for a part of life (``good_times.yaml``): the years ahead cut wherever the
dasha, Jupiter or Saturn changes, each stretch weighed for career, marriage or wealth, with the
reasons.

The weighing is a transparent tally; each factor that counts is listed in plain words.

Dashas (BPHS: a period gives what its lord rules, occupies, aspects and forms):
- the antardasha lord (full weight) and the mahadasha lord (half): rules or occupies the area's
  main house 2, a supporting house 1; aspects the main house 1; is its significator (karaka) 1;
  forms a positive yoga for the area (or a Raja yoga or the like with the main house's lord) 1.5;
  exalted or in its own sign 0.5; debilitated, combust or in the 6th, 8th or 12th -0.5 each (the
  6th counts as a supporting house for career);
- the planets the old books name for the event itself, 1: for marriage, the lord of the sign or
  Navamsha sign where the 7th lord stands, and a planet together with the 7th lord (Jataka Parijata
  14.28-29); for wealth, a planet together with the 11th lord (15.72);
- the antardasha lord counted from the mahadasha lord: an angle or trine 0.5; the 6th, 8th or 12th
  -0.5.

Transits counted from the Moon (Phaladeepika 26.2-7, 18-23 and 31-32):
- Jupiter in the 2nd, 5th, 7th, 9th or 11th: 1.5; elsewhere -0.5. Jupiter in the area's main house
  or aspecting it: 1;
- for marriage, Jupiter in a trine to the sign or Navamsha sign of the 7th lord: 0.5
  (Phaladeepika 10.14);
- Saturn in the 3rd, 6th or 11th: 1; in the 4th or 8th (the dhaiya): -1.5; in the 1st (the peak of
  Sade Sati): -1.5; in the 12th or 2nd (its other phases): -1; in the 5th, 7th, 9th or 10th: -0.5;
- a planet in a hard place does no harm in its own or exaltation sign (26.31), and one in a good
  place gives nothing in its sign of debilitation (26.32). The same verse also names an enemy's
  sign; that is left out, for the reviewer to decide;
- Jupiter or Saturn in a hard place does no harm in a sign where it has 5 or more of its 8
  Ashtakavarga points (26.41 and BPHS 72.30-31; "5 or more" is ours, after Saravali 54.2).

Rahu and Ketu rule no sign: they act for the lord of the sign they stand in.
"""

import datetime as dt
import re
from collections.abc import Iterable
from functools import cache
from itertools import pairwise
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.aspects import graha_aspected_signs
from jyotish_engine.chrono import julian_day_ut, utc_from_julian_day
from jyotish_engine.dignity import Dignity, debilitation_sign, sign_lord
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import ChartFacts
from jyotish_engine.transits import SignSpan, house_from
from jyotish_engine.vimshottari import DashaPeriod
from jyotish_interpret.chart import ChartView
from jyotish_interpret.findings import Finding
from jyotish_interpret.rules import Domain, Kind
from jyotish_server.reports import format as fmt
from jyotish_server.reports.chapters import ordinal, the

_FROZEN = ConfigDict(frozen=True, extra="forbid")
Grade = Literal["strong", "good", "small", "quiet"]
YEAR = 365.25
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
PEAK_DAYS = 30
SHORTEST_DAYS = 14
"""A shorter stretch is joined to the one before it."""
GOOD_POINTS = 5
JUPITER_GOOD = (2, 5, 7, 9, 11)
SATURN_GOOD = (3, 6, 11)
TRINE = (1, 5, 9)
DETAILED = 6
"""How many of the coming windows are told in full."""
_ANGLE_OR_TRINE = (1, 4, 5, 7, 9, 10)
_DUSTHANA = (6, 8, 12)
_HIGH = {Dignity.EXALTED: "exalted", Dignity.OWN: "in its own sign",
         Dignity.MOOLATRIKONA: "in its moolatrikona sign"}  # fmt: skip
_GRAHAS = re.compile("|".join(g.value for g in Graha))


class _Use(BaseModel):
    model_config = _FROZEN

    strong: str
    good: str
    small: str


class _Least(BaseModel):
    """The least a period needs for its grade."""

    model_config = _FROZEN

    strong: float
    good: float
    small: float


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
    """One stretch of time, weighed."""

    model_config = _FROZEN

    title: str
    dates: str
    start: dt.date
    end: dt.date
    grade: Grade
    label: str
    score: float
    best_part: str | None
    """The dates of its strongest stretch, when that is not all of it."""
    sky: tuple[str, ...]
    """Why now: what Jupiter and Saturn are doing, in plain words."""
    reasons: tuple[str, ...]
    """What the dasha lords bring."""
    cautions: tuple[str, ...]
    use: str | None
    running: bool


class GoodTimes(BaseModel):
    """The windows ahead for one part of life."""

    model_config = _FROZEN

    key: str
    title: str
    headline: tuple[str, ...]
    """The answer first: now, next, best."""
    short: str
    """One sentence for the opening page."""
    yogas: tuple[tuple[str, str], ...]
    """(the yoga, the planets whose periods bring it forward)"""
    periods: tuple[GoodPeriod, ...]
    """Every stretch of the years ahead, in order."""
    windows: tuple[GoodPeriod, ...]
    """The next few that are not quiet, told in full."""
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
        self.named = self._named()
        self._cache: dict[Graha, tuple[float, list[str], list[str]]] = {}

    def _named(self) -> dict[Graha, str]:
        """The planets Jataka Parijata names for the event itself, and why."""
        house = {"marriage": 7, "wealth": 11}.get(self.area.key)
        if house is None:
            return {}
        view, lord = self.view, self.view.lord_of_house(house)
        sign = view.bodies[lord].sign
        why = {
            g: f"stands together with {the(lord)}, which rules your {ordinal(house)} house"
            for g in view.bodies
            if g is not lord and view.bodies[g].sign is sign
        }
        if house == 7:
            for place, where in ((sign, "sign"), (view.varga_sign(lord, 9), "Navamsha sign")):
                if (host := sign_lord(place)) is not lord:
                    why.setdefault(
                        host,
                        f"rules the {where} that holds {the(lord)}, the planet of your marriage",
                    )
        return why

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
            why.append(f"{name} looks at (aspects) your {_listed(map(ordinal, seen))} house")
        if g in area.karakas:
            score += 1
            why.append(f"{name} stands for {area.noun} in every chart")
        if g in self.named:
            score += 1
            why.append(f"{name} {self.named[g]}; the old books look to its periods for {area.noun}")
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
            care.append(f"{name} is at its weakest (debilitated), so results take more effort")
        if self.facts.combust.get(g):
            score -= 0.5
            care.append(f"{name} is too close to the Sun (combust) to act freely")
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


def _span_at(spans: Iterable[SignSpan], jd: float) -> SignSpan | None:
    return next((s for s in spans if s.contains(jd)), None)


def _harmless(g: Graha, sign: Rashi) -> bool:
    """In its own or exaltation sign a planet in a hard place does no harm (Phaladeepika 26.31)."""
    return sign_lord(sign) is g or (debilitation_sign(g) + 6) % 12 == sign


def _points(weigher: _Weigher, g: Graha, sign: Rashi) -> int:
    """The planet's own Ashtakavarga points in a sign, of 8."""
    table = weigher.facts.ashtakavarga
    return table.bav[g][int(sign)] if table else 0


def _marriage_trine(weigher: _Weigher, sign: Rashi) -> bool:
    """Jupiter in a trine to the sign or Navamsha sign of the 7th lord (Phaladeepika 10.14)."""
    lord = weigher.view.lord_of_house(7)
    places = (weigher.view.bodies[lord].sign, weigher.view.varga_sign(lord, 9))
    return any(house_from(sign, place) in TRINE for place in places)


def _sky(weigher: _Weigher, jd: float) -> tuple[float, list[str], list[str], bool]:
    """Jupiter and Saturn on a day: (points, what supports, what slows, whether Jupiter helps)."""
    transits, view, area = weigher.facts.transits, weigher.view, weigher.area
    if transits is None:
        return 0.0, [], [], False
    score, good, bad, helped = 0.0, [], [], False
    if jupiter := _span_at(transits.spans[Graha.JUPITER], jd):
        house = house_from(jupiter.sign, transits.moon_sign)
        sees = {jupiter.sign, *graha_aspected_signs(Graha.JUPITER, jupiter.sign)}
        touched = [h for h in area.main if view.sign_of_house(h) in sees]
        if house in JUPITER_GOOD and debilitation_sign(Graha.JUPITER) is not jupiter.sign:
            score, helped = score + 1.5, True
            good.append(
                f"Jupiter, the planet of good fortune, is in {jupiter.sign.english}, "
                f"{ordinal(house)} from your Moon, where it supports you"
            )
        elif (
            house not in JUPITER_GOOD
            and not _harmless(Graha.JUPITER, jupiter.sign)
            and _points(weigher, Graha.JUPITER, jupiter.sign) < GOOD_POINTS
        ):
            score -= 0.5
        if touched:
            score, helped = score + 1, True
            good.append(
                f"Jupiter blesses your {_listed(map(ordinal, touched))} house, the house of "
                f"{area.noun}"
            )
        if area.key == "marriage" and _marriage_trine(weigher, jupiter.sign):
            score, helped = score + 0.5, True
            good.append(
                "Jupiter stands in harmony with the planet that rules your marriage, a time "
                "the old books name for weddings"
            )
    if saturn := _span_at(transits.spans[Graha.SATURN], jd):
        house = house_from(saturn.sign, transits.moon_sign)
        if house in SATURN_GOOD:
            if debilitation_sign(Graha.SATURN) is not saturn.sign:
                score += 1
                good.append(
                    f"Saturn is {ordinal(house)} from your Moon, where it rewards steady work"
                )
        elif _harmless(Graha.SATURN, saturn.sign):
            if house in (12, 1, 2, 4, 8):
                name = "Shani dhaiya" if house in (4, 8) else "Sade Sati"
                good.append(
                    f"{name} is running, but Saturn is strong in {saturn.sign.english}, where the "
                    "old books say it does no harm"
                )
        elif (points := _points(weigher, Graha.SATURN, saturn.sign)) >= GOOD_POINTS:
            if house in (12, 1, 2, 4, 8):
                name = "Shani dhaiya" if house in (4, 8) else "Sade Sati"
                good.append(
                    f"{name} is running, but Saturn has {points} of its 8 points in "
                    f"{saturn.sign.english} in your chart, and the old books say that it does "
                    "good in such a sign"
                )
        elif house in (4, 8):
            score -= 1.5
            bad.append("Shani dhaiya is running, so things move slowly and need a second try")
        elif house == 1:
            score -= 1.5
            bad.append("Sade Sati is at its peak, so go steadily and avoid haste")
        elif house in (12, 2):
            score -= 1
            bad.append("Sade Sati is running, so expect more work for the same result")
        else:
            score -= 0.5
            bad.append(
                f"Saturn is {ordinal(house)} from your Moon, where results come a little slower"
            )
    return score, good, bad, helped


class _Stretch(BaseModel):
    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    lo: float
    hi: float
    antar: DashaPeriod
    grade: Grade
    score: float
    sky: tuple[str, ...]
    reasons: tuple[str, ...]
    cautions: tuple[str, ...]
    slow: tuple[str, ...]
    """Saturn's part of the cautions."""


def _cuts(facts: ChartFacts, start: float, end: float) -> list[float]:
    """Where the dasha, Jupiter or Saturn changes, without slivers."""
    marks = [a.start_jd for a in facts.vimshottari.antardashas]
    if facts.transits is not None:
        marks += [
            s.start_jd for g in (Graha.JUPITER, Graha.SATURN) for s in facts.transits.spans[g]
        ]
    cuts = [start]
    for jd in sorted(m for m in marks if start < m < end):
        if jd - cuts[-1] >= SHORTEST_DAYS:
            cuts.append(jd)
    return [*cuts, end]


def _stretch(weigher: _Weigher, lo: float, hi: float) -> _Stretch | None:
    area, middle = weigher.area, (lo + hi) / 2
    antar = next(
        (a for a in weigher.facts.vimshottari.antardashas if a.start_jd <= middle < a.end_jd), None
    )
    if antar is None:
        return None
    maha = antar.path[0]
    score, why, care = weigher.lord(antar.lord)
    reasons, cautions = list(why), list(care)
    if maha is not antar.lord:
        points, maha_why, maha_care = weigher.lord(maha)
        score += points / 2
        reasons += maha_why
        cautions += maha_care
    linked = bool(reasons)
    if linked:
        points, good, bad = weigher.together(maha, antar.lord)
        score += points
        reasons += [good] if good else []
        cautions += [bad] if bad else []
    points, sky, slow, helped = _sky(weigher, middle)
    score += points
    least = area.grades
    grade: Grade = "quiet"
    if linked and score >= least.strong:
        grade = "strong"
    elif linked and score >= least.good:
        grade = "good"
    elif linked and helped and score >= least.small:
        grade = "small"
    return _Stretch(
        lo=lo, hi=hi, antar=antar, grade=grade, score=score, sky=tuple(sky),
        slow=tuple(slow),
        reasons=tuple(dict.fromkeys(reasons)), cautions=tuple(dict.fromkeys([*slow, *cautions])),
    )  # fmt: skip


def _joined(stretches: list[_Stretch]) -> list[list[_Stretch]]:
    """Neighbours that are open (any grade but quiet) are one window; so are quiet neighbours."""
    out: list[list[_Stretch]] = []
    for s in stretches:
        if out and (out[-1][-1].grade == "quiet") == (s.grade == "quiet"):
            out[-1].append(s)
        else:
            out.append([s])
    return out


def good_times(
    facts: ChartFacts,
    findings: Iterable[Finding],
    key: str,
    zone: dt.tzinfo,
    now: dt.datetime,
    years: int = 15,
) -> GoodTimes:
    """The windows of the next ``years`` for one area. Needs the birth time (for the houses)."""
    texts = good_times_texts()
    area = next(a for a in texts.areas if a.key == key)
    weigher = _Weigher(facts, ChartView.from_facts(facts), area, findings)
    today = julian_day_ut(now)
    of_age = facts.birth.jd_ut + area.from_age * YEAR
    start = max(today, of_age)
    end = start + years * YEAR

    def day(jd: float) -> dt.date:
        return utc_from_julian_day(jd).astimezone(zone).date()

    cuts = _cuts(facts, start, end)
    stretches = [s for a, b in pairwise(cuts) if (s := _stretch(weigher, a, b)) is not None]
    periods = []
    for group in _joined(stretches):
        # A peak of a few days is not a time to plan by, unless it is all there is.
        long = [s for s in group if s.hi - s.lo >= PEAK_DAYS] or group
        best = max(long, key=lambda s: s.score)
        lo, hi = group[0].lo, group[-1].hi
        lords = dict.fromkeys(
            f"{s.antar.path[0].value} mahadasha, {s.antar.lord.value} antardasha" for s in group
        )
        later: dict[str, str] = {}  # each of Saturn's cautions once, from when it starts
        for s in group:
            for c in s.slow:
                if c not in best.slow:
                    later.setdefault(c, f"{c} (from {fmt.date(day(s.lo))})")
        part = f"{fmt.date(day(best.lo))} to {fmt.date(day(best.hi))}"
        periods.append(
            GoodPeriod(
                title="; then ".join(lords),
                dates=f"{fmt.date(day(lo))} to {fmt.date(day(hi))}",
                start=day(lo),
                end=day(hi),
                grade=best.grade,
                label=texts.grades[best.grade],
                score=best.score,
                best_part=part if len(group) > 1 and best.grade != "quiet" else None,
                sky=best.sky,
                reasons=best.reasons,
                cautions=(*best.cautions, *(later.values() if best.grade != "quiet" else ())),
                use=None if best.grade == "quiet" else getattr(area.use, best.grade),
                running=lo <= today < hi,
            )
        )
    headline = _headline(periods, area)
    return GoodTimes(
        key=area.key,
        title=area.title,
        headline=headline,
        short=headline[0] if len(headline) == 1 else headline[1],
        yogas=tuple((name, _listed(g.value for g in planets)) for name, planets in weigher.yogas
                    if planets),
        periods=tuple(periods),
        windows=tuple(p for p in periods if p.grade != "quiet")[:DETAILED],
        years=years,
        quiet_note=texts.quiet_note,
        young_note=texts.young_note.format(age=area.from_age) if of_age > today else None,
        not_advice=texts.not_advice,
    )  # fmt: skip


_SAID = {
    "strong": "is an especially good time",
    "good": "is a good time",
    "small": "there is a small opening",
}


def _headline(periods: list[GoodPeriod], area: TimedArea) -> tuple[str, ...]:
    """The answer first: how it is now, when it next opens, and the best stretch of these years."""
    lines = []
    now = next((p for p in periods if p.running), None)
    ahead = [p for p in periods if not p.running]
    if now is not None:
        until = fmt.date(now.end)
        lines.append(
            f"Right now is a quieter time for {area.noun}, until {until}."
            if now.grade == "quiet"
            else f"Right now {_SAID[now.grade]} for {area.noun}, until {until}."
        )
    opening = next((p for p in ahead if p.grade != "quiet"), None)
    if opening is not None:
        part = f", strongest from {opening.best_part}" if opening.best_part else ""
        lines.append(f"The next window is {opening.dates}{part}.")
    best = max((p for p in ahead if p.grade in ("strong", "good")), key=lambda p: p.score,
               default=None)  # fmt: skip
    if best is not None and best is not opening:
        lines.append(f"The strongest time of these years is {best.best_part or best.dates}.")
    if opening is None:
        lines.append("After that no window stands out; progress comes through steady effort.")
    return tuple(lines)
