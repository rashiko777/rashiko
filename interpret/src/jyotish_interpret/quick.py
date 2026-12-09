"""Quick readings: the common one-condition readings, named the same way every time.

The Rule Studio's simple form ("Add a reading") offers these instead of the full condition editor.
Each pattern turns a few choices into the rule's id, name and condition, so that the same choice
always gives the same id: a reading that already exists is found (and its text edited) instead of
being added twice. :func:`recognise` reads an id back into its pattern and choices; the tests use it
to check that every such rule tests exactly what its id says.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict

from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.nakshatra import Nakshatra

PLANETS = [g.value for g in Graha]
SIGNS = [r.english for r in Rashi]
NAKSHATRAS = [n.english for n in Nakshatra]
HOUSES = list(range(1, 13))
DIGNITIES = {"exalted": "exalted", "debilitated": "debilitated", "own": "in its own sign"}
_NODES = ("Rahu", "Ketu")


def _ordinal(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


class Choice(BaseModel):
    """One dropdown in the sentence."""

    model_config = ConfigDict(frozen=True)

    name: str
    label: str
    options: list[str | int]
    option_labels: list[str] | None = None


class QuickPattern(BaseModel):
    """What the website shows: the sentence, split around its dropdowns."""

    model_config = ConfigDict(frozen=True)

    name: str
    title: str
    """Shown in the list of what a reading can be about."""
    sentence: list[str | Choice]
    """Words and dropdowns, read in order, e.g. ["When", planet, "is in the", house, "house"]."""


class QuickDraft(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    when: dict[str, Any]


@dataclass(frozen=True)
class _Pattern:
    public: QuickPattern
    build: Callable[[dict[str, Any]], QuickDraft]
    id_regex: re.Pattern[str]
    read_id: Callable[[re.Match[str]], dict[str, Any]]


def _planet(label: str = "Planet", *, nodes: bool = True, name: str = "planet") -> Choice:
    return Choice(name=name, label=label, options=[p for p in PLANETS if nodes or p not in _NODES])


_HOUSE = Choice(
    name="house", label="House", options=list(HOUSES), option_labels=[_ordinal(h) for h in HOUSES]
)
_G = "|".join(p.lower() for p in PLANETS)
_SIGN_RE = "|".join(s.lower() for s in SIGNS)
_NAK_RE = "|".join(_slug(n) for n in NAKSHATRAS)
_NAK_BY_SLUG = {_slug(n): n for n in NAKSHATRAS}


def _in_house(c: dict[str, Any]) -> QuickDraft:
    planet, house = c["planet"], int(c["house"])
    return QuickDraft(
        id=f"{planet.lower()}-in-house-{house}",
        name=f"{planet} in the {_ordinal(house)} house",
        when={"block": "planet_in_house", "planet": planet, "from": "Lagna", "houses": [house]},
    )


def _lagna(c: dict[str, Any]) -> QuickDraft:
    sign = c["sign"]
    return QuickDraft(
        id=f"lagna-{sign.lower()}",
        name=f"Lagna in {sign}",
        when={"block": "point_in_sign", "point": "Lagna", "signs": [sign]},
    )


def _in_sign(c: dict[str, Any]) -> QuickDraft:
    planet, sign = c["planet"], c["sign"]
    if planet == "Moon":  # the Moon's sign readings are the Moon-sign readings
        return QuickDraft(
            id=f"moon-sign-{sign.lower()}",
            name=f"Moon in {sign}",
            when={"block": "point_in_sign", "point": "Moon", "signs": [sign]},
        )
    return QuickDraft(
        id=f"{planet.lower()}-in-{sign.lower()}",
        name=f"{planet} in {sign}",
        when={"block": "planet_in_sign", "planet": planet, "signs": [sign]},
    )


def _in_nakshatra(c: dict[str, Any]) -> QuickDraft:
    planet, nakshatra = c["planet"], c["nakshatra"]
    prefix = "moon-nakshatra" if planet == "Moon" else f"{planet.lower()}-in-nakshatra"
    return QuickDraft(
        id=f"{prefix}-{_slug(nakshatra)}",
        name=f"{planet} in {nakshatra} nakshatra",
        when={"block": "point_in_nakshatra", "point": planet, "nakshatras": [nakshatra]},
    )


def _lord_in_house(c: dict[str, Any]) -> QuickDraft:
    lord_of, house = int(c["lord_of"]), int(c["house"])
    return QuickDraft(
        id=f"lord-{lord_of}-in-house-{house}",
        name=f"Lord of the {_ordinal(lord_of)} in the {_ordinal(house)} house",
        when={"block": "house_lord_in_house", "house": lord_of, "from": "Lagna", "houses": [house]},
    )


def _together(c: dict[str, Any]) -> QuickDraft:
    if c["planet"] == c["other"]:
        raise ValueError("choose two different planets")
    a, b = sorted((c["planet"], c["other"]), key=PLANETS.index)
    return QuickDraft(
        id=f"{a.lower()}-{b.lower()}-together",
        name=f"{a} and {b} together",
        when={"block": "planets_conjunct", "planets": [a, b]},
    )


def _dignity(c: dict[str, Any]) -> QuickDraft:
    planet, state = c["planet"], c["dignity"]
    if planet in _NODES:
        raise ValueError("Rahu and Ketu have no agreed dignities")
    return QuickDraft(
        id=f"{planet.lower()}-{state}",
        name=f"{planet} {DIGNITIES[state]}",
        when={"block": "planet_dignity", "planet": planet, "dignities": [state]},
    )


def _retrograde(c: dict[str, Any]) -> QuickDraft:
    planet = c["planet"]
    return QuickDraft(
        id=f"{planet.lower()}-retrograde",
        name=f"{planet} retrograde",
        when={"block": "planet_retrograde", "planet": planet},
    )


def _combust(c: dict[str, Any]) -> QuickDraft:
    planet = c["planet"]
    return QuickDraft(
        id=f"{planet.lower()}-combust",
        name=f"{planet} combust",
        when={"block": "planet_combust", "planet": planet},
    )


def _atmakaraka(c: dict[str, Any]) -> QuickDraft:
    planet = c["planet"]
    return QuickDraft(
        id=f"atmakaraka-{planet.lower()}",
        name=f"{planet} as Atmakaraka",
        when={"block": "chara_karaka", "planet": planet, "karaka": "Atmakaraka"},
    )


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


_PATTERNS: tuple[_Pattern, ...] = (
    _Pattern(
        QuickPattern(
            name="lagna",
            title="The Lagna (rising sign)",
            sentence=["When the Lagna is", Choice(name="sign", label="Sign", options=list(SIGNS))],
        ),
        _lagna,
        re.compile(rf"^lagna-({_SIGN_RE})$"),
        lambda m: {"sign": _cap(m[1])},
    ),
    _Pattern(
        QuickPattern(
            name="in_house",
            title="A planet in a house",
            sentence=["When", _planet(), "is in the", _HOUSE, "house"],
        ),
        _in_house,
        re.compile(rf"^({_G})-in-house-(\d{{1,2}})$"),
        lambda m: {"planet": _cap(m[1]), "house": int(m[2])},
    ),
    _Pattern(
        QuickPattern(
            name="in_sign",
            title="A planet in a sign",
            sentence=[
                "When",
                _planet(),
                "is in",
                Choice(name="sign", label="Sign", options=list(SIGNS)),
            ],
        ),
        _in_sign,
        re.compile(rf"^(?:({_G})-in-|moon-sign-)({_SIGN_RE})$"),
        lambda m: {"planet": _cap(m[1] or "moon"), "sign": _cap(m[2])},
    ),
    _Pattern(
        QuickPattern(
            name="in_nakshatra",
            title="A planet in a nakshatra",
            sentence=[
                "When",
                _planet(),
                "is in",
                Choice(name="nakshatra", label="Nakshatra", options=list(NAKSHATRAS)),
                "nakshatra",
            ],
        ),
        _in_nakshatra,
        re.compile(rf"^(?:({_G})-in-nakshatra-|moon-nakshatra-)({_NAK_RE})$"),
        lambda m: {"planet": _cap(m[1] or "moon"), "nakshatra": _NAK_BY_SLUG[m[2]]},
    ),
    _Pattern(
        QuickPattern(
            name="lord_in_house",
            title="The lord of a house in another house",
            sentence=[
                "When the lord of the",
                Choice(
                    name="lord_of",
                    label="House it rules",
                    options=list(HOUSES),
                    option_labels=[_ordinal(h) for h in HOUSES],
                ),
                "house is in the",
                _HOUSE,
                "house",
            ],
        ),
        _lord_in_house,
        re.compile(r"^lord-(\d{1,2})-in-house-(\d{1,2})$"),
        lambda m: {"lord_of": int(m[1]), "house": int(m[2])},
    ),
    _Pattern(
        QuickPattern(
            name="together",
            title="Two planets together (in one sign)",
            sentence=[
                "When",
                _planet(),
                "and",
                _planet("Other planet", name="other"),
                "are in the same sign",
            ],
        ),
        _together,
        re.compile(rf"^({_G})-({_G})-together$"),
        lambda m: {"planet": _cap(m[1]), "other": _cap(m[2])},
    ),
    _Pattern(
        QuickPattern(
            name="dignity",
            title="A planet exalted, debilitated or in its own sign",
            sentence=[
                "When",
                _planet(nodes=False),
                "is",
                Choice(
                    name="dignity",
                    label="Dignity",
                    options=list(DIGNITIES),
                    option_labels=list(DIGNITIES.values()),
                ),
            ],
        ),
        _dignity,
        re.compile(rf"^({_G})-({'|'.join(DIGNITIES)})$"),
        lambda m: {"planet": _cap(m[1]), "dignity": m[2]},
    ),
    _Pattern(
        QuickPattern(
            name="retrograde",
            title="A planet retrograde",
            sentence=["When", _planet(nodes=False), "is retrograde"],
        ),
        _retrograde,
        re.compile(rf"^({_G})-retrograde$"),
        lambda m: {"planet": _cap(m[1])},
    ),
    _Pattern(
        QuickPattern(
            name="combust",
            title="A planet combust (too close to the Sun)",
            sentence=["When", _planet(nodes=False), "is combust"],
        ),
        _combust,
        re.compile(rf"^({_G})-combust$"),
        lambda m: {"planet": _cap(m[1])},
    ),
    _Pattern(
        QuickPattern(
            name="atmakaraka",
            title="The Atmakaraka (Jaimini)",
            sentence=[
                "When",
                Choice(name="planet", label="Planet", options=[p for p in PLANETS if p != "Ketu"]),
                "is the Atmakaraka",
            ],
        ),
        _atmakaraka,
        re.compile(rf"^atmakaraka-({_G})$"),
        lambda m: {"planet": _cap(m[1])},
    ),
)
_BY_NAME = {p.public.name: p for p in _PATTERNS}


def patterns() -> list[QuickPattern]:
    return [p.public for p in _PATTERNS]


def build(pattern: str, choices: dict[str, Any]) -> QuickDraft:
    """The id, name and condition for these choices (ValueError for an impossible choice)."""
    if pattern not in _BY_NAME:
        raise ValueError(f"unknown kind of reading {pattern!r}")
    found = _BY_NAME[pattern]
    for part in found.public.sentence:
        if isinstance(part, Choice) and choices.get(part.name) not in part.options:
            raise ValueError(f"choose a {part.label.lower()}")
    return found.build(choices)


def recognise(rule_id: str) -> tuple[str, dict[str, Any]] | None:
    """The pattern and choices an id was made from, or None if it is not a quick-reading id."""
    for p in _PATTERNS:
        if match := p.id_regex.match(rule_id):
            return p.public.name, p.read_id(match)
    return None
