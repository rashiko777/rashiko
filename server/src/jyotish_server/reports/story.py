"""The plain answer for career, marriage and money (``story.yaml``): what an astrologer would say
across the table. The same factors as the technical chapters, each told as what it means in life,
with its reason and book in a small line underneath."""

import datetime as dt
from collections.abc import Iterable
from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import julian_day_ut
from jyotish_engine.dignity import Dignity, sign_lord
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import LAGNA, ChartFacts
from jyotish_interpret.chart import ChartView
from jyotish_interpret.findings import Finding
from jyotish_server.reports import format as fmt
from jyotish_server.reports.chapters import LABELS, ordinal, the
from jyotish_server.reports.good_times import GoodTimes, good_times_texts
from jyotish_server.reports.transit_report import remedy_texts

_FROZEN = ConfigDict(frozen=True, extra="forbid")
BENEFICS = (Graha.JUPITER, Graha.VENUS, Graha.MERCURY, Graha.MOON)
MALEFICS = (Graha.SUN, Graha.MARS, Graha.SATURN, Graha.RAHU, Graha.KETU)
HIGH = (Dignity.EXALTED, Dignity.OWN, Dignity.MOOLATRIKONA)
HOSTILE = (Dignity.ENEMY, Dignity.GREAT_ENEMY)
HELPFUL_HOUSES = (1, 4, 5, 7, 9, 10)
HARD_HOUSES = (6, 8, 12)
STRONG, WEAK = 30, 25
"""Points: 30 or more strong, fewer than 25 weak (BPHS 72.3-6)."""
AVERAGE = 28
WHEN_YEARS = 20
LABEL = {
    "career": LABELS[0],
    "wealth": LABELS[0],
    "marriage": LABELS[1],
    "children": LABELS[1],
    "health": LABELS[2],
}
OTHER_AREAS = ("health", "education", "children", "home", "fortune")
"""The parts of life without good times of their own, in reading order."""


class _AreaText(BaseModel):
    model_config = _FROZEN

    title: str
    nature: str
    main: tuple[int, ...] = ()
    karakas: tuple[Graha, ...] = ()
    """Career, marriage and money have theirs in ``good_times.yaml``."""
    note: str | None = None
    things: dict[int, str]
    book: dict[int, str]
    verdict: dict[str, str]
    points: dict[str, str]
    lord_strong: str
    lord_weak: str
    lord_enemy: str
    lord_combust: str
    lord_good_house: str
    lord_hard_house: str
    with_benefic: str
    karaka_strong: str
    karaka_weak: str
    jupiter: str
    malefic_in: str | None = None
    yoga: str = ""
    do: tuple[str, ...]


class _Points(BaseModel):
    model_config = _FROZEN

    how: str
    high: str
    middle: str
    low: str


class _MarriageTiming(BaseModel):
    model_config = _FROZEN

    title: str
    late: str
    mixed: str
    slight: str
    early: str
    open: str
    enemy: str
    weak: str
    combust: str
    points: str
    malefic: str
    early_yoga: str
    late_yoga: str


class _Sources(BaseModel):
    """What a planet points to: kinds of work, or where gains come from."""

    model_config = _FROZEN

    title: str
    intro: str
    planets: dict[Graha, str]


class _When(BaseModel):
    model_config = _FROZEN

    intro: str
    none: str
    after: str


class _StoryTexts(BaseModel):
    model_config = _FROZEN

    points: _Points
    when: _When
    words: tuple[tuple[str, str], ...]
    areas: dict[str, _AreaText]
    marriage_timing: _MarriageTiming
    sources: dict[str, _Sources]
    remedy: str


@cache
def story_texts() -> _StoryTexts:
    path = Path(__file__).parent / "story.yaml"
    return _StoryTexts.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


class StoryPoint(BaseModel):
    """One thing the chart shows: what it means, and why (the small print)."""

    model_config = _FROZEN

    text: str
    because: str


class Meter(BaseModel):
    """A house's points, on a scale people can read."""

    model_config = _FROZEN

    thing: str
    points: int
    level: str
    """high, middle or low"""
    verdict: str
    meaning: str
    position: int
    """Where it stands on the drawn scale (15 to 45 points), in percent."""


class Timing(BaseModel):
    """Whether marriage leans early or late, with the signs."""

    model_config = _FROZEN

    title: str
    answer: str
    signs: tuple[str, ...]


class Sources(BaseModel):
    """The kinds of work, or the sources of income, the chart points to."""

    model_config = _FROZEN

    title: str
    intro: str
    points: tuple[StoryPoint, ...]


class Story(BaseModel):
    model_config = _FROZEN

    key: str
    title: str
    answer: tuple[str, ...]
    meters: tuple[Meter, ...]
    how_points: str
    nature_title: str
    nature: tuple[str, ...]
    helps: tuple[StoryPoint, ...]
    slows: tuple[StoryPoint, ...]
    timing: Timing | None
    sources: Sources | None = None
    do: tuple[str, ...]
    words: tuple[tuple[str, str], ...]
    note: str | None = None
    when: tuple[tuple[str, str], ...] = ()
    """(dates, why) of the periods that bring it forward, for a part without good times."""
    when_text: tuple[str, ...] = ()


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


class _Teller:
    def __init__(
        self, facts: ChartFacts, findings: Iterable[Finding], key: str, times: GoodTimes | None
    ) -> None:
        self.facts, self.times, self.key = facts, times, key
        self.view = ChartView.from_facts(facts)
        self.findings = {f.rule_id: f for f in findings}
        self.text = story_texts().areas[key]
        timed = next((a for a in good_times_texts().areas if a.key == key), None)
        self.main = timed.main if timed else self.text.main
        self.own_karakas = timed.karakas if timed else self.text.karakas
        self.helps: list[StoryPoint] = []
        self.slows: list[StoryPoint] = []

    def say(self, to: list[StoryPoint], text: str, because: str) -> None:
        to.append(StoryPoint(text=_cap(text), because=because))

    def sav(self, house: int) -> int:
        assert self.facts.ashtakavarga is not None
        return self.facts.ashtakavarga.sav[int(self.view.sign_of_house(house))]

    def lord(self, house: int) -> None:
        """The planet in charge of a main house."""
        t, view, book = self.text, self.view, self.text.book[house]
        g = view.lord_of_house(house)
        thing = t.things[house]
        dignity = view.dignity_of(g)
        sign = view.bodies[g].sign.english
        place = view.house_of(g.value)
        who = f"{_cap(the(g))} rules your {ordinal(house)} house"
        if dignity in HIGH:
            kind = "exalted" if dignity is Dignity.EXALTED else "in its own sign"
            self.say(self.helps, t.lord_strong.format(thing=thing), f"{who} and is {kind} ({book})")
        elif dignity is Dignity.DEBILITATED:
            self.say(
                self.slows, t.lord_weak.format(thing=thing), f"{who} and is debilitated ({book})"
            )
        elif dignity in HOSTILE:
            self.say(
                self.slows, t.lord_enemy.format(thing=thing),
                f"{who} and stands in {sign}, an enemy's sign ({book})",
            )  # fmt: skip
        if self.facts.combust.get(g):
            self.say(
                self.slows, t.lord_combust.format(thing=thing),
                f"{who} and is combust, too close to the Sun ({book})",
            )  # fmt: skip
        if place in HARD_HOUSES and dignity not in HIGH:  # BPHS 18.2: not when own or exalted
            self.say(
                self.slows, t.lord_hard_house.format(thing=thing),
                f"{who} and stands in the {ordinal(place)} ({book})",
            )  # fmt: skip
        elif place in HELPFUL_HOUSES:
            self.say(
                self.helps, t.lord_good_house.format(thing=thing),
                f"{who} and stands in the {ordinal(place)} ({book})",
            )  # fmt: skip
        friends = [b for b in BENEFICS if b is not g and view.bodies[b].sign is view.bodies[g].sign]
        if friends:
            names = " and ".join(the(b) for b in friends)
            why = f"{who}, together with {names} ({book})"
            self.say(self.helps, t.with_benefic.format(thing=thing), why)

    def around(self, house: int) -> None:
        """What looks at or stands in a main house."""
        t, view = self.text, self.view
        sign = view.sign_of_house(house)
        if view.aspects(Graha.JUPITER, sign) or Graha.JUPITER in view.occupants(house):
            self.say(
                self.helps, t.jupiter.format(thing=t.things[house]),
                f"Jupiter {'stands in' if Graha.JUPITER in view.occupants(house) else 'aspects'} "
                f"your {ordinal(house)} house",
            )  # fmt: skip
        if t.malefic_in:
            for g in view.occupants(house):
                if g in MALEFICS:
                    self.say(
                        self.slows, t.malefic_in.format(planet=_cap(the(g))),
                        f"{_cap(the(g))} in the {ordinal(house)} house (BPHS 18.16)",
                    )  # fmt: skip

    def karakas(self) -> None:
        lords = {self.view.lord_of_house(h) for h in self.main}
        strong, weak = [], []
        for g in self.own_karakas:
            if g in lords:
                continue  # told already, as the ruler
            dignity = self.view.dignity_of(g)
            name, sign = the(g), self.view.bodies[g].sign.english
            if dignity is Dignity.DEBILITATED or self.facts.combust.get(g):
                kind = "debilitated" if dignity is Dignity.DEBILITATED else "combust"
                weak.append((name, f"{name} is {kind}"))
            elif self.view.house_of(g.value) in HARD_HOUSES and dignity not in HIGH:
                where = ordinal(self.view.house_of(g.value))
                weak.append((name, f"{name} stands in the {where} house, a difficult one"))
            elif dignity in HIGH:
                kind = "exalted" if dignity is Dignity.EXALTED else "in its own sign"
                strong.append((name, f"{name} is {kind}, in {sign}"))
        for found, to, one in (
            (strong, self.helps, self.text.karaka_strong),
            (weak, self.slows, self.text.karaka_weak),
        ):
            if found:
                names = " and ".join(n for n, _why in found)
                text = one.format(planet=_cap(names))
                if len(found) > 1:
                    text = (
                        text.replace("which stands for", "which stand for")
                        .replace(" is strong in", " are strong in")
                        .replace(" needs support in", " need support in")
                        .replace(". It adds", ". They add")
                    )
                self.say(to, text, _cap("; ".join(why for _n, why in found)))

    def yogas(self) -> None:
        for name, planets in self.times.yogas[:2] if self.times else ():
            short = name.split(" (")[0]
            self.say(
                self.helps,
                self.text.yoga.format(yoga=short, planets=planets),
                f"{name}, formed by {planets}",
            )

    def meter(self, house: int) -> Meter:
        p, texts = self.sav(house), story_texts().points
        level = "high" if p >= STRONG else "low" if p < WEAK else "middle"
        return Meter(
            thing=self.text.things[house],
            points=p,
            level=level,
            verdict=getattr(texts, level).format(points=p, short=AVERAGE - p),
            meaning=self.text.points[level],
            position=max(0, min(100, round((p - 15) / 30 * 100))),
        )

    def nature(self) -> tuple[str, ...]:
        """The readings that describe the person in this part of life, without their headings."""
        view, label = self.view, LABEL.get(self.key)
        main = self.main[0]
        lord = view.lord_of_house(main)
        ids = [
            f"lord-{main}-in-house-{view.house_of(lord.value)}",
            f"lagna-{view.sign_of_house(1).english.lower()}",
            *(f"{g.value.lower()}-in-house-{main}" for g in view.occupants(main)),
            f"{self.own_karakas[0].value.lower()}-in-"
            f"{view.bodies[self.own_karakas[0]].sign.english.lower()}",
        ]
        if self.key == "children":
            ids = ids[:1]  # the others describe love, not children
        out = []
        for rule_id in ids:
            if label is None:  # the house ruler's reading opens with what it means
                if rule_id == ids[0] and (found := self.findings.get(rule_id)):
                    out.append(" ".join(found.text.split("\n\n")[0].replace("-\n", "-").split()))
            elif found := self.findings.get(rule_id):
                for para in found.text.split("\n\n"):
                    flat = " ".join(para.replace("-\n", "-").split())
                    if flat.startswith(f"{label}: "):
                        out.append(flat.removeprefix(f"{label}: "))
        return tuple(dict.fromkeys(out))


def _marriage_timing(teller: _Teller) -> Timing:
    """The signs of an early or a late marriage, as BPHS chapter 18 gives them."""
    facts, view, t = teller.facts, teller.view, story_texts().marriage_timing
    lord, venus, first = view.lord_of_house(7), Graha.VENUS, view.lord_of_house(1)
    name, dignity = _cap(the(lord)), view.dignity_of(lord)
    late, early = [], []
    if dignity in HOSTILE:
        late.append(t.enemy.format(planet=name, sign=view.bodies[lord].sign.english))
    elif dignity is Dignity.DEBILITATED:
        late.append(t.weak.format(planet=name))
    if facts.combust.get(lord):
        late.append(t.combust.format(planet=name))
    late += [t.malefic.format(planet=_cap(the(g))) for g in view.occupants(7) if g in MALEFICS]
    if (points := teller.sav(7)) < WEAK:
        late.append(t.points.format(points=points))

    def house(g: Graha) -> int:
        return view.house_of(g.value)

    navamsa = facts.vargas[9]

    def ninth(g: Graha) -> int:
        return (int(navamsa[g.value]) - int(navamsa[LAGNA])) % 12 + 1

    def lord_of(sign: Rashi) -> Graha:
        return sign_lord(sign)

    host = lord_of(view.bodies[venus].sign)
    together = host is not Graha.MARS and view.bodies[host].sign is view.bodies[Graha.MARS].sign
    for holds, verse, planets, ages in (
        (house(venus) == 2 and together, 30, "Venus and the ruler of its sign", "22 and 27"),
        (house(lord) == 12 and ninth(first) == 7, 31,
         f"{name} and your Lagna's ruler", "23 and 26"),
        (house(view.lord_of_house(8)) == 7 and ninth(venus) == 1, 32,
         "the 8th house's ruler and Venus", "25 and 33"),
        (house(venus) == 5 and house(Graha.RAHU) in (5, 9), 33, "Venus and Rahu", "31 and 33"),
        (house(venus) == 1 and house(lord) == 7, 34, f"Venus and {the(lord)}", "27 and 30"),
    ):  # fmt: skip
        if holds:
            late.append(t.late_yoga.format(verse=verse, planets=planets, ages=ages))
    if lord_of(view.bodies[lord].sign) in BENEFICS and view.dignity_of(venus) in HIGH:
        early.append(t.early_yoga.format(planet=name))
    answer = (
        t.late if len(late) >= 2 and len(late) >= 2 * len(early)
        else t.mixed if late and early
        else t.late if len(late) > 1
        else t.slight if late
        else t.early if early
        else t.open
    )  # fmt: skip
    return Timing(title=t.title, answer=answer, signs=(*late, *early))


def _sources(teller: _Teller) -> Sources | None:
    """Work: the Navamsha lord of the 10th lord from the Lagna, the Moon and the Sun (Phaladeepika
    5.1-8, Jataka Parijata 15.43-50). Income: the planets in the 11th, else its lord (15.67-71)."""
    view = teller.view
    found: dict[Graha, list[str]] = {}
    if teller.key == "career":
        book = "Phaladeepika 5.1-8, Jataka Parijata 15.43-50"
        for start, name in (
            (view.sign_of_house(1), "rising sign"),
            (view.bodies[Graha.MOON].sign, "Moon"),
            (view.bodies[Graha.SUN].sign, "Sun"),
        ):
            tenth = sign_lord(Rashi((int(start) + 9) % 12))
            host = sign_lord(view.varga_sign(tenth, 9))
            found.setdefault(host, []).append(name)
        because = {
            g: f"{_cap(the(g))} rules the Navamsha sign of the 10th lord counted from your "
            f"{' and your '.join(names)} ({book})"
            for g, names in found.items()
        }
    elif teller.key == "wealth":
        planets = [g for g in view.occupants(11) if g not in (Graha.RAHU, Graha.KETU)]
        because = {
            g: f"{_cap(the(g))} stands in your 11th house, the house of gains "
            "(Jataka Parijata 15.67-68)"
            for g in planets
        } or {
            (lord := view.lord_of_house(11)): f"{_cap(the(lord))} rules your 11th house, the house "
            "of gains (Jataka Parijata 15.71)"
        }
    else:
        return None
    text = story_texts().sources[teller.key]
    return Sources(
        title=text.title,
        intro=text.intro,
        points=tuple(StoryPoint(text=text.planets[g], because=why) for g, why in because.items()),
    )


def _remedy(teller: _Teller) -> str | None:
    """The planet to support: the main ruler if something holds it back, else a weak karaka."""
    view, facts = teller.view, teller.facts
    for house in teller.main:
        g = view.lord_of_house(house)
        if (
            view.dignity_of(g) in (*HOSTILE, Dignity.DEBILITATED)
            or facts.combust.get(g)
            or (view.house_of(g.value) in HARD_HOUSES and view.dignity_of(g) not in HIGH)
        ):
            why = f"which rules your house of {teller.text.things[house]}"
            break
    else:
        return None
    r = remedy_texts().planets[g]
    return story_texts().remedy.format(
        planet=_cap(the(g)), why=why, day=r.day, worship=" ".join(r.worship.split()),
        gifts=r.gifts, conduct=r.conduct,
    )  # fmt: skip


def _when(teller: _Teller, zone: dt.tzinfo, now: dt.datetime) -> tuple[tuple[str, str], ...]:
    """The next sub-periods of the planets in charge of this part of life."""
    facts, view = teller.facts, teller.view
    why: dict[Graha, str] = {}
    for h in teller.main:
        why[view.lord_of_house(h)] = f"rules your {ordinal(h)} house"
        for g in view.occupants(h):
            why.setdefault(g, f"stands in your {ordinal(h)} house")
    for g in teller.own_karakas:
        why.setdefault(g, f"stands for {teller.text.things[teller.main[0]]} in every chart")
    start = julian_day_ut(now)
    out = []
    for a in facts.vimshottari.antardashas:
        if a.end_jd <= start or a.start_jd >= start + WHEN_YEARS * 365.25 or a.lord not in why:
            continue
        begin = fmt.date(max(a.start, now).astimezone(zone).date())
        end = fmt.date(a.end.astimezone(zone).date())
        out.append((
            f"{begin} to {end}",
            f"{_cap(the(a.lord))} {why[a.lord]} ({a.path[0].value} mahadasha, "
            f"{a.lord.value} antardasha)",
        ))  # fmt: skip
    return tuple(out[:3])


def tell_area(
    facts: ChartFacts, findings: Iterable[Finding], key: str, zone: dt.tzinfo, now: dt.datetime
) -> Story:
    """The story of a part of life without good times of its own (``OTHER_AREAS``)."""
    texts = story_texts().when
    when = _when(teller := _Teller(facts, findings, key, None), zone, now)
    story = _told(teller)
    return story.model_copy(
        update={"when": when, "when_text": (texts.intro, texts.after) if when else (texts.none,)}
    )


def tell(facts: ChartFacts, findings: Iterable[Finding], times: GoodTimes) -> Story:
    """The story of one part of life. Needs the birth time (for the houses)."""
    return _told(_Teller(facts, findings, times.key, times))


def _told(teller: _Teller) -> Story:
    main, times = teller.main, teller.times
    meters = tuple(teller.meter(h) for h in main)
    for house in main:
        teller.lord(house)
        teller.around(house)
    for house, m in zip(main, meters, strict=True):
        why = f"{m.points} points in your {ordinal(house)} house, where 28 is average (BPHS 72.3-6)"
        if m.level == "high":
            teller.say(teller.helps, f"Your house of {m.thing} is strong in itself.", why)
        elif m.level == "low":
            weak = f"Your house of {m.thing} is weak in itself, so it needs patience."
            teller.say(teller.slows, weak, why)
    teller.karakas()
    teller.yogas()
    helps, slows = teller.helps, teller.slows
    lean = len(helps) - len(slows)
    level = "strong" if lean >= 3 else "effort" if lean < 0 else "steady"
    if level == "strong" and any(m.level == "low" for m in meters):
        level = "steady"  # planets can help a weak house, not make it a strong one
    verdict = teller.text.verdict[level]
    timing = _marriage_timing(teller) if teller.key == "marriage" else None
    answer = [verdict, *([timing.answer] if timing else [])]
    if times:
        answer.append(" ".join(times.headline))
    remedy = _remedy(teller) if times else None  # once per planet is enough in a whole report
    return Story(
        key=teller.key,
        note=teller.text.note,
        title=teller.text.title,
        answer=tuple(answer),
        meters=meters,
        how_points=story_texts().points.how,
        nature_title=teller.text.nature,
        nature=teller.nature(),
        helps=tuple(dict.fromkeys(helps)),
        slows=tuple(dict.fromkeys(slows)),
        timing=timing,
        sources=_sources(teller),
        do=(*teller.text.do, *([remedy] if remedy else [])),
        words=story_texts().words,
    )
