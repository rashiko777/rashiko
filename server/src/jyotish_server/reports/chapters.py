"""The chapters of the interpreted report, as the larger Indian reports arrange them: the Lagna,
the Moon sign and the birth nakshatra first, then yogas and doshas, then each planet and each
house with its facts and its readings. Each finding is placed once; whatever no chapter claims
stays in the life-area sections (see ``life.py``).

What each planet and house stands for is in ``chapters.yaml``.
"""

import re
from collections.abc import Iterable
from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.dignity import sign_lord
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import LAGNA, ChartFacts
from jyotish_engine.panchanga import Karana, Paksha, Panchanga, Vara, Yoga
from jyotish_interpret.chart import ChartView
from jyotish_interpret.findings import Finding
from jyotish_interpret.rules import Kind
from jyotish_server.reports import format as fmt
from jyotish_server.reports.chart_readings import (
    aspect_text,
    chart_readings,
    nakshatra_text,
    pada_text,
    sign_on_house,
    varga_lagna_text,
    varga_planet_text,
)

_FROZEN = ConfigDict(frozen=True, extra="forbid")
LABELS = ("Work and money", "Relationships", "Health and energy", "Mind and mood")
"""Paragraph labels in readings ("Work and money: ..."), shown in bold."""
OLD_BOOKS = "In the old books"
"""The label of what the cited verse itself says, good and hard, in plain words."""
_LORD_ID = re.compile(r"^lord-(\d+)-in-house-(\d+)$")


class Passage(BaseModel):
    model_config = _FROZEN

    heading: str
    kind: Kind
    label: str | None
    """ "Yoga" or "Dosha" for combinations whose name does not already say so."""
    paragraphs: tuple[str, ...]
    placement: str | None = None
    """For a house lord: which planet it is in this chart and where it sits."""
    composed: bool = False
    """Written from the chart's facts and report texts, not from a rule's finding."""


class Chapter(BaseModel):
    model_config = _FROZEN

    title: str
    intro: str
    facts: tuple[tuple[str, str], ...] = ()
    passages: tuple[Passage, ...] = ()
    note: str | None = None
    group: str
    """The part of the report it belongs to (e.g. "Your planets"), shown once before its first."""
    svgs: tuple[str, ...] = ()
    """A chart drawn at the top of the chapter (the divisional chart it reads)."""
    key: str = ""
    """What it reads, for reports that keep only some chapters: "lagna", "moon-sign",
    "nakshatra", "panchanga", "yogas", "doshas", "planet-Sun", "house-10", "varga-10",
    "area-career" (``life_areas.yaml``), "numerology"."""


def points_in_words(house: int, points: int) -> str:
    """A house's Ashtakavarga total, said so that anyone can place it. For the 6th, 8th and 12th
    (troubles, losses) fewer points are the better ones (notes to BPHS 72.6)."""
    if house in (6, 8, 12):
        verdict = (
            "low, which is good here: fewer troubles"
            if points < 25
            else "high, so this side of life asks for care"
            if points >= 30
            else "average"
        )
    else:
        verdict = "strong" if points >= 30 else "average" if points >= 25 else "weak"
    return f"{points}: {verdict} (an average house has 28)"


class HouseText(BaseModel):
    model_config = _FROZEN

    about: str
    high: str
    low: str


class HouseScore(BaseModel):
    """A house's points in the table of all twelve."""

    model_config = _FROZEN

    house: str
    about: str
    points: int
    verdict: str
    good: bool | None
    """True for the favourable side, False for the one that needs care, None in between."""
    meaning: str


class ChapterTexts(BaseModel):
    model_config = _FROZEN

    planets: dict[Graha, str]
    houses: dict[int, str]
    house_points: dict[int, HouseText]
    house_middle: str


@cache
def chapter_texts() -> ChapterTexts:
    data = yaml.safe_load((Path(__file__).parent / "chapters.yaml").read_text(encoding="utf-8"))
    texts = ChapterTexts.model_validate(data)
    if set(texts.planets) != set(Graha) or not (
        set(texts.houses) == set(texts.house_points) == set(range(1, 13))
    ):
        raise ValueError("chapters.yaml needs every planet and every house")
    return texts


_TITHIS = (
    "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi", "Saptami", "Ashtami",
    "Navami", "Dashami", "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi",
)  # fmt: skip


class PanchangaTexts(BaseModel):
    model_config = _FROZEN

    intro: str
    vara: dict[str, str]
    paksha: dict[Paksha, str]
    tithi: dict[str, str]
    yoga: dict[str, str]
    karana: dict[Karana, str]


@cache
def panchanga_texts() -> PanchangaTexts:
    path = Path(__file__).parent / "panchanga_readings.yaml"
    texts = PanchangaTexts.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    expected: dict[str, set[str]] = {
        "vara": {v.english for v in Vara},
        "paksha": {str(k) for k in Paksha},
        "tithi": {*_TITHIS, "Purnima", "Amavasya"},
        "yoga": {y.english for y in Yoga},
        "karana": {str(k) for k in Karana},
    }
    for part, names in expected.items():
        if {str(k) for k in getattr(texts, part)} != names:
            raise ValueError(f"panchanga_readings.yaml: {part} must cover {sorted(names)}")
    return texts


@cache
def lagna_planets() -> dict[str, str]:
    """For each Lagna: its friendly and difficult planets (BPHS)."""
    path = Path(__file__).parent / "lagna_details.yaml"
    data: dict[str, str] = yaml.safe_load(path.read_text(encoding="utf-8"))
    if set(data) != {r.english for r in Rashi}:
        raise ValueError("lagna_details.yaml needs every sign")
    return data


def composed_passage(heading: str, *paragraphs: str) -> Passage:
    return Passage(
        heading=heading, kind=Kind.PLACEMENT, label=None, paragraphs=paragraphs, composed=True
    )


def nakshatra_passage(facts: ChartFacts, view: ChartView, g: Graha) -> Passage:
    row = facts.planet_table.planets[g]
    return composed_passage(
        f"{row.nakshatra.english}: deity, symbol and pada",
        nakshatra_text(row.nakshatra),
        pada_text(row.pada, view.varga_sign(g, 9)),
    )


def aspect_passage(view: ChartView, g: Graha, *, explain: bool = False) -> Passage | None:
    """``explain`` adds how aspects work (for the first planet chapter that has any)."""
    houses = [h for h in range(1, 13) if view.aspects(g, view.sign_of_house(h))]
    if not houses:
        return None
    intro = (" ".join(chart_readings().aspect_intro.split()),) if explain else ()
    return composed_passage(
        f"Where {the(g)} looks: its aspects",
        *intro,
        *(aspect_text(g, h) for h in houses),
    )


def lagna_passages(sign: Rashi) -> tuple[Passage, ...]:
    return (
        composed_passage(
            "Friendly and difficult planets for your Lagna", lagna_planets()[sign.english]
        ),
    )


def tithi_key(number: int) -> str:
    """1-30 -> the tithi's name without the fortnight (15 is Purnima, 30 Amavasya)."""
    if number == 15:
        return "Purnima"
    if number == 30:
        return "Amavasya"
    return _TITHIS[(number - 1) % 15]


def panchanga_chapter(p: Panchanga) -> "Chapter":
    texts = panchanga_texts()
    tithi = tithi_key(p.tithi.number)
    paksha = "" if tithi in ("Purnima", "Amavasya") else f"{p.tithi.paksha.value} "
    parts = (
        (f"Weekday: {p.vara.english}", (texts.vara[p.vara.english],)),
        (f"Tithi: {paksha}{tithi}", (texts.paksha[p.tithi.paksha], texts.tithi[tithi])),
        (f"Yoga: {p.yoga.yoga.english}", (texts.yoga[p.yoga.yoga.english],)),
        (f"Karana: {p.karana.value}", (texts.karana[p.karana],)),
    )
    return Chapter(
        title="Your birth panchanga",
        intro=texts.intro,
        facts=(
            ("Weekday (vara)", f"{p.vara.english}, ruled by {the(p.vara.lord)}"),
            ("Tithi", f"{paksha}{tithi} ({p.tithi.paksha.value} paksha)"),
            ("Nakshatra", p.nakshatra.english),
            ("Yoga", p.yoga.yoga.english),
            ("Karana", p.karana.value),
        ),
        key="panchanga",
        passages=tuple(
            Passage(heading=h, kind=Kind.PLACEMENT, label=None, paragraphs=paras)
            for h, paras in parts
        ),
        group="You",
    )


def ordinal(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def the(g: Graha) -> str:
    return f"the {g.value}" if g in (Graha.SUN, Graha.MOON) else g.value


def passage(finding: Finding) -> Passage:
    label = {Kind.YOGA: "Yoga", Kind.DOSHA: "Dosha"}.get(finding.kind)
    if label and label.casefold() in finding.name.casefold():
        label = None  # "Harsha Yoga" needs no "Yoga" badge
    paragraphs = tuple(
        p.strip().replace("\n", " ") for p in finding.text.split("\n\n") if p.strip()
    )
    return Passage(heading=finding.name, kind=finding.kind, label=label, paragraphs=paragraphs)


def lord_passage(finding: Finding) -> Passage:
    """A house-lord reading, opened by the planet that is that lord in this chart."""
    match = _LORD_ID.match(finding.rule_id)
    assert match is not None
    planet = finding.evidence[0].split(",", 1)[0]  # "Saturn, lord of the 7th house ..., is in"
    if planet in ("Sun", "Moon"):
        planet = f"the {planet}"
    of, sits = int(match[1]), int(match[2])
    where = "in its own house" if of == sits else f"in your {ordinal(sits)} house"
    return passage(finding).model_copy(
        update={
            "placement": f"In your chart {planet} rules the {ordinal(of)} house and sits {where}."
        }
    )


def _list(items: Iterable[str]) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _cap(text: str) -> str:
    """Capitalise the first letter only ("the Sun and Mars" -> "The Sun and Mars")."""
    return text[:1].upper() + text[1:]


def _houses(numbers: Iterable[int]) -> str:
    return _list(ordinal(n) for n in numbers)


class _Pool:
    """The findings not yet placed in a chapter."""

    def __init__(self, findings: Iterable[Finding]) -> None:
        self.left = {f.rule_id: f for f in findings}

    def take(self, test: "re.Pattern[str] | str") -> list[Finding]:
        if isinstance(test, str):
            found = [self.left.pop(test)] if test in self.left else []
        else:
            found = [self.left.pop(rid) for rid in [r for r in self.left if test.match(r)]]
        return found


def _planet_facts(
    facts: ChartFacts, view: ChartView, g: Graha, lagna_known: bool
) -> list[tuple[str, str]]:
    row = facts.planet_table.planets[g]
    rows = [
        ("Sign", f"{row.rashi.english}, {fmt.dms(row.deg_in_sign)}"),
        (
            "Nakshatra",
            f"{row.nakshatra.english}, pada {row.pada} (lord {row.nakshatra_lord.value})",
        ),
    ]
    if lagna_known:
        rows.append(("House", f"{ordinal(row.house)} from the Lagna"))
    rows.append(("From the Moon", f"{ordinal(view.house_of(g.value, counted_from='Moon'))} house"))
    dignity = view.dignity_of(g)
    if dignity is not None:
        rows.append(("Dignity", dignity.value.capitalize()))
    if lagna_known and view.lords_of(g):
        rows.append(
            (
                "Rules",
                f"the {_houses(view.lords_of(g))} house{'s' if len(view.lords_of(g)) > 1 else ''}",
            )
        )
    motion = "Retrograde" if row.retrograde and g not in (Graha.RAHU, Graha.KETU) else "Direct"
    if g in (Graha.RAHU, Graha.KETU):
        motion = "Always retrograde (the nodes move backwards)"
    elif g in (Graha.SUN, Graha.MOON):
        motion = "Always direct"
    rows.append(("Motion", motion))
    if g not in (Graha.SUN, Graha.RAHU, Graha.KETU):
        rows.append(("Combust", "Yes: close to the Sun" if facts.combust[g] else "No"))
    together = [
        the(o) for o in Graha if o is not g and facts.planet_table.planets[o].rashi is row.rashi
    ]
    rows.append(("In the same sign", _cap(_list(together)) if together else "No other planet"))
    if lagna_known:
        aspected = [h for h in range(1, 13) if view.aspects(g, view.sign_of_house(h))]
        if aspected:
            rows.append(("Aspects", f"the {_houses(aspected)} houses"))
    rows.append(("Navamsa (D9)", view.varga_sign(g, 9).english))
    return rows


def planet_chapters(
    facts: ChartFacts, view: ChartView, pool: _Pool, lagna_known: bool
) -> list[Chapter]:
    texts = chapter_texts()
    chapters = []
    explained = False
    for g in Graha:
        name = g.value.lower()
        found = (
            []
            if g is Graha.MOON
            else pool.take(f"{name}-in-{facts.planet_table.planets[g].rashi.english.lower()}")
        )
        if g is not Graha.MOON:
            found += pool.take(re.compile(rf"^{name}-in-nakshatra-"))
        found += pool.take(re.compile(rf"^{name}-in-house-\d+$"))
        found += pool.take(f"atmakaraka-{name}")
        found += pool.take(f"{name}-retrograde") + pool.take(f"{name}-combust")
        found += pool.take(re.compile(rf"^{name}-[a-z]+-together$"))  # read under the first
        extra: list[Passage] = []
        if g is not Graha.MOON:  # the Moon's is in the birth nakshatra chapter
            extra.append(nakshatra_passage(facts, view, g))
        aspects = aspect_passage(view, g, explain=not explained) if lagna_known else None
        if aspects is not None:
            extra.append(aspects)
            explained = True
        chapters.append(
            Chapter(
                title=f"{g.value} in your chart",
                intro=texts.planets[g],
                facts=tuple(_planet_facts(facts, view, g, lagna_known)),
                passages=(*map(passage, found), *extra),
                group="Your planets",
                key=f"planet-{g.value}",
            )
        )
    return chapters


def house_chapters(
    facts: ChartFacts, view: ChartView, pool: _Pool, notes: dict[int, str]
) -> list[Chapter]:
    texts = chapter_texts()
    chapters = []
    for h in range(1, 13):
        sign = view.sign_of_house(h)
        lord = view.lord_of_house(h)
        rows = [
            ("Sign", sign.english),
            (
                "Lord",
                f"{lord.value}, in your {ordinal(facts.planet_table.planets[lord].house)} house",
            ),
            (
                "Planets in it",
                _cap(_list(the(g) for g in view.occupants(h))) if view.occupants(h) else "None",
            ),
        ]
        aspecting = [the(g) for g in Graha if view.aspects(g, sign)]
        rows.append(("Aspected by", _cap(_list(aspecting)) if aspecting else "No planet"))
        if facts.ashtakavarga is not None:
            points = facts.ashtakavarga.sav[int(sign)]
            rows.append(("Points", points_in_words(h, points)))
        lords = pool.take(re.compile(rf"^lord-{h}-in-house-\d+$"))
        chapters.append(
            Chapter(
                title=f"The {ordinal(h)} house",
                intro=texts.houses[h],
                facts=tuple(rows),
                passages=(
                    composed_passage(
                        f"{sign.english} on the {ordinal(h)} house", sign_on_house(h, sign)
                    ),
                    *map(lord_passage, lords),
                ),
                note=notes.get(h),
                group="Your houses",
                key=f"house-{h}",
            )
        )
    return chapters


def house_scores(facts: ChartFacts) -> tuple[HouseScore, ...]:
    """All twelve houses' points with what each means in life."""
    if facts.ashtakavarga is None:
        return ()
    texts = chapter_texts()
    view = ChartView.from_facts(facts)
    out = []
    for h in range(1, 13):
        points = facts.ashtakavarga.sav[int(view.sign_of_house(h))]
        side = "high" if points >= 30 else "low" if points < 25 else None
        good = None if side is None else (side == "high") != (h in (6, 8, 12))
        text = texts.house_points[h]
        out.append(
            HouseScore(
                house=ordinal(h),
                about=text.about,
                points=points,
                verdict="Average"
                if good is None
                else ("Good" if h in (6, 8, 12) else "Strong")
                if good
                else "Needs care",
                good=good,
                meaning=getattr(text, side) if side else texts.house_middle,
            )
        )
    return tuple(out)


def build_chapters(
    facts: ChartFacts,
    findings: Iterable[Finding],
    *,
    lagna_known: bool,
    house_notes: dict[int, str] | None = None,
) -> tuple[list[Chapter], list[Finding]]:
    """The chapters, and the findings no chapter took (in their original order)."""
    view = ChartView.from_facts(facts)
    pool = _Pool(findings)
    lagna = facts.planet_table.lagna.rashi
    moon = facts.planet_table.planets[Graha.MOON]
    chapters: list[Chapter] = []
    keys = {
        "Your Lagna": "lagna",
        "Your Moon sign": "moon-sign",
        "Your birth nakshatra": "nakshatra",
    }
    front = (
        (
            "Your Lagna",
            re.compile(r"^lagna-"),
            f"Your Lagna, the sign rising in the east at your birth, is {lagna.english}.",
        ),
        (
            "Your Moon sign",
            re.compile(r"^moon-sign-"),
            f"Your Moon sign (rashi) is {moon.rashi.english}: the sign the Moon occupied at birth.",
        ),
        (
            "Your birth nakshatra",
            re.compile(r"^moon-nakshatra-"),
            f"Your birth nakshatra is {moon.nakshatra.english}, pada {moon.pada}: the lunar "
            f"mansion the Moon occupied at birth. Its lord, {the(moon.nakshatra_lord)}, rules "
            "the first dasha of your life.",
        ),
    )
    for title, test, intro in front:
        if title == "Your Lagna" and not lagna_known:
            continue
        found = pool.take(test)
        extra: tuple[Passage, ...] = ()
        if title == "Your Lagna":
            extra = lagna_passages(lagna)
        elif title == "Your birth nakshatra":
            extra = (nakshatra_passage(facts, view, Graha.MOON),)
        if found or extra:
            chapters.append(
                Chapter(
                    title=title,
                    intro=intro,
                    passages=(*map(passage, found), *extra),
                    group="You",
                    key=keys[title],
                )
            )
    chapters.append(panchanga_chapter(facts.panchanga))
    for kind, title, intro in (
        (
            Kind.YOGA,
            "Yogas in your chart",
            "Yogas are combinations of planets that classical texts single out for their "
            "results. Each is listed with what it promises; its results show most in the dashas "
            "of the planets that form it.",
        ),
        (
            Kind.DOSHA,
            "Doshas in your chart",
            "Doshas are combinations that call for care. They are described calmly: a dosha is one "
            "factor among many, often softened by others in the same chart.",
        ),
    ):
        strength = {"strong": 0, "medium": 1, "weak": 2}
        found = sorted(
            (f for f in pool.left.values() if f.kind is kind),
            key=lambda f: (strength[f.effect.strength], f.name),
        )
        for f in found:
            del pool.left[f.rule_id]
        if found:
            chapters.append(
                Chapter(
                    title=title,
                    intro=intro,
                    passages=tuple(map(passage, found)),
                    group="You",
                    key="yogas" if kind is Kind.YOGA else "doshas",
                )
            )
    chapters += planet_chapters(facts, view, pool, lagna_known)
    if lagna_known:
        chapters += house_chapters(facts, view, pool, house_notes or {})
    return chapters, list(pool.left.values())


def varga_chapters(
    facts: ChartFacts, divisions: Iterable[int], svgs: dict[int, tuple[str, ...]]
) -> list[Chapter]:
    """One chapter per divisional chart that has readings (``chart_readings.yaml``): what it is read
    for, its Lagna and each planet in it. Divisions without readings are skipped (ADR-0015's
    companion rule: interpret only where there is a validated method)."""
    texts = chart_readings()
    birth = facts.vargas[1]
    chapters = []
    for d in divisions:
        if d not in texts.vargas:
            continue
        signs = facts.vargas[d]
        lagna = signs[LAGNA]

        def house(sign: Rashi, lagna: Rashi = lagna) -> int:
            return (int(sign) - int(lagna)) % 12 + 1

        lord_sign = signs[sign_lord(lagna).value]
        name = texts.vargas[d].name
        short = name.split(" (")[1].rstrip(")")
        chapters.append(
            Chapter(
                title=name,
                intro=" ".join(texts.vargas[d].intro.split()),
                facts=(
                    ("Lagna", lagna.english),
                    ("Lagna lord", f"{sign_lord(lagna).value}, {ordinal(house(lord_sign))} house"),
                    *(
                        (
                            g.value,
                            f"{signs[g.value].english}, {ordinal(house(signs[g.value]))} house",
                        )
                        for g in Graha
                    ),
                ),
                passages=(
                    composed_passage(
                        f"The Lagna of your {short}",
                        varga_lagna_text(d, lagna, house(lord_sign), lord_sign),
                    ),
                    *(
                        composed_passage(
                            f"{g.value} in your {short}",
                            varga_planet_text(
                                g, d, house(signs[g.value]), signs[g.value], birth[g.value]
                            ),
                        )
                        for g in Graha
                    ),
                ),
                group="Your divisional charts",
                svgs=svgs.get(d, ()),
                key=f"varga-{d}",
            )
        )
    return chapters
