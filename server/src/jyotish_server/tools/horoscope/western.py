"""The Western Sun sign horoscope: tropical zodiac, solar houses, whole-sign aspects to the Sun
sign, retrogrades, the lunar phase and the Moon's exact aspects of the day, scored into five
areas (docs/specs/daily-horoscope.md §4). Shares no rules with the Vedic horoscope.
"""

import datetime as dt
from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Final, Literal

import yaml
from pydantic import BaseModel, ConfigDict, model_validator

from jyotish_engine.domain import WesternBody
from jyotish_engine.ephemeris import BodyPosition, Ephemeris, TropicalEphemeris
from jyotish_engine.profile import CalculationProfile
from jyotish_engine.western import (
    HARMONIOUS,
    PHASES,
    TENSE,
    ZODIAC,
    Aspect,
    ExactAspect,
    aspect_within,
    lunar_phase,
    moon_aspects,
    sign_of,
    solar_house,
    whole_sign_aspect,
)
from jyotish_server.orders.catalog import SkyPlace
from jyotish_server.tools.horoscope.common import (
    AREA_TITLE,
    AREAS,
    HEADLINE,
    Area,
    AreaKey,
    DailyHoroscope,
    Factor,
    PlanetRow,
    SignHoroscope,
    Window,
    date_label,
    day_window,
    moon_moves,
    score,
    sign_change,
    strongest,
    tone_of,
)

B = WesternBody
DATES: Final = (
    "21 Mar to 19 Apr",
    "20 Apr to 20 May",
    "21 May to 20 Jun",
    "21 Jun to 22 Jul",
    "23 Jul to 22 Aug",
    "23 Aug to 22 Sep",
    "23 Sep to 22 Oct",
    "23 Oct to 21 Nov",
    "22 Nov to 21 Dec",
    "22 Dec to 19 Jan",
    "20 Jan to 18 Feb",
    "19 Feb to 20 Mar",
)
"""The usual dates of each Sun sign (the cusp moves by a day between years)."""

CONJUNCTION_VALUE: Final[dict[WesternBody, int]] = {
    B.SUN: 1,
    B.MOON: 1,
    B.MERCURY: 1,
    B.VENUS: 1,
    B.JUPITER: 1,
    B.MARS: 1,
    B.URANUS: 0,
    B.NEPTUNE: 0,
    B.PLUTO: 0,
    B.SATURN: -1,
}
"""A planet in the reader's own sign (spec §4.2)."""

WEIGHTS: Final[dict[AreaKey, dict[WesternBody, int]]] = {
    "general": {B.MOON: 3, B.SUN: 2, B.JUPITER: 1},
    "career": {B.SATURN: 2, B.MOON: 1, B.SUN: 1, B.MARS: 1, B.MERCURY: 1},
    "finance": {B.VENUS: 2, B.JUPITER: 2, B.MOON: 1},
    "relationships": {B.VENUS: 3, B.MOON: 2, B.MARS: 1},
    "health": {B.MOON: 2, B.MARS: 2, B.SUN: 1, B.SATURN: 1},
}
"""Spec §4.3: the whole-sign aspect factors."""

SIGNIFIES: Final[dict[WesternBody, tuple[AreaKey, ...]]] = {
    B.SUN: ("general", "career", "health"),
    B.MERCURY: ("career",),
    B.VENUS: ("finance", "relationships"),
    B.MARS: ("career", "relationships", "health"),
    B.JUPITER: ("general", "finance"),
    B.SATURN: ("career", "health"),
    B.URANUS: ("general",),
    B.NEPTUNE: ("general",),
    B.PLUTO: ("general",),
}
"""The areas a body's retrograde or the Moon's aspect to it touch (spec §4.2)."""

SCORED_RETROGRADES: Final = (B.MERCURY, B.VENUS, B.MARS)

Quality = Literal["harmonious", "tense", "conjunction"]


def quality(aspect: Aspect) -> Quality:
    if aspect in HARMONIOUS:
        return "harmonious"
    if aspect in TENSE:
        return "tense"
    return "conjunction"


def aspect_value(body: WesternBody, aspect: Aspect | None) -> int:
    if aspect is None:
        return 0
    if aspect is Aspect.CONJUNCTION:
        return CONJUNCTION_VALUE[body]
    return 1 if aspect in HARMONIOUS else -1


_HOUSES = tuple(range(1, 13))
_OTHERS = tuple(b for b in WesternBody if b is not B.MOON)


class WesternTexts(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    houses: dict[int, str]
    """The solar houses' areas of life, e.g. 2: "money and possessions"."""
    areas: dict[AreaKey, dict[int, str]]
    """Each area's text by the Moon's solar house."""
    aspects: dict[WesternBody, dict[Quality, str]]
    """Each body (not the Moon) in harmonious aspect, tense aspect or conjunction."""
    retrograde: dict[WesternBody, str]
    phases: dict[str, str]

    @model_validator(mode="after")
    def _complete(self) -> "WesternTexts":
        if set(self.areas) != set(AREAS) or tuple(sorted(self.houses)) != _HOUSES:
            raise ValueError("every area and house is needed")
        if any(tuple(sorted(t)) != _HOUSES for t in self.areas.values()):
            raise ValueError("every area needs houses 1 to 12")
        if set(self.aspects) != set(_OTHERS) or any(len(q) != 3 for q in self.aspects.values()):
            raise ValueError("aspects: every body but the Moon, in all three qualities")
        if set(self.retrograde) != set(SCORED_RETROGRADES) or set(self.phases) != set(PHASES):
            raise ValueError("retrograde (Mercury, Venus, Mars) and all eight phases are needed")
        return self


@cache
def western_texts() -> WesternTexts:
    with (Path(__file__).parent / "western.yaml").open(encoding="utf-8") as handle:
        return WesternTexts.model_validate(yaml.safe_load(handle))


def _aspect_line(body: WesternBody, aspect: Aspect, sign: str) -> str:
    phrase = western_texts().aspects[body][quality(aspect)]
    if aspect is Aspect.CONJUNCTION:
        return f"{body.value} is in your sign: {phrase}"
    return f"{body.value} {aspect.verb} your sign from {sign}: {phrase}"


def read_sign(
    reader: int,
    positions: Mapping[WesternBody, BodyPosition],
    day_aspects: list[tuple[str, ExactAspect]],
) -> tuple[tuple[Area, ...], tuple[PlanetRow, ...], int]:
    """``day_aspects``: the Moon's exact aspects of the day, with their local clock times."""
    texts = western_texts()
    houses = {b: solar_house(sign_of(p.longitude), reader) for b, p in positions.items()}
    aspects = {b: whole_sign_aspect(h) for b, h in houses.items()}
    moon = houses[B.MOON]
    phase = PHASES[lunar_phase(positions[B.SUN].longitude, positions[B.MOON].longitude)]

    def sign_name(body: WesternBody) -> str:
        return ZODIAC[sign_of(positions[body].longitude)]

    areas = []
    for key in AREAS:
        factors = []
        for body, weight in WEIGHTS[key].items():
            aspect = aspects[body]
            factors.append(
                Factor(
                    name=body.value,
                    weight=weight,
                    value=aspect_value(body, aspect),
                    why=_aspect_line(body, aspect, sign_name(body))
                    if aspect and body is not B.MOON
                    else None,
                )
            )
        for body in SCORED_RETROGRADES:
            if positions[body].retrograde and key in SIGNIFIES[body]:
                factors.append(
                    Factor(
                        name=f"{body.value} retrograde",
                        weight=1,
                        value=-1,
                        why=texts.retrograde[body],
                    )
                )
        for clock, exact in day_aspects:
            if key in SIGNIFIES[exact.body]:
                line = texts.aspects[exact.body][quality(exact.aspect)]
                factors.append(
                    Factor(
                        name=f"Moon {exact.aspect.value} {exact.body.value}",
                        weight=1,
                        value=aspect_value(exact.body, exact.aspect),
                        why=f"At {clock} the Moon {exact.aspect.verb} {exact.body.value}: {line}",
                    )
                )
        value = score(factors)
        text = texts.areas[key][moon]
        if key == "general":
            text = f"{text} {texts.phases[phase]}"
        areas.append(
            Area(
                key=key,
                title=AREA_TITLE[key],
                tone=tone_of(value),
                score=round(value, 2),
                text=text,
                why=strongest(factors, tone_of(value)),
            )
        )
    rows = tuple(
        PlanetRow(
            body=b.value,
            sign=sign_name(b),
            house=houses[b],
            status=aspect.value if (aspect := aspects[b]) else "no aspect",
            retrograde=positions[b].retrograde,
        )
        for b in WesternBody
    )
    return tuple(areas), rows, moon


def _sky(
    positions: Mapping[WesternBody, BodyPosition],
    day_aspects: list[tuple[str, ExactAspect]],
    window: Window,
    change: float | None,
) -> tuple[str, ...]:
    moon_sign = sign_of(positions[B.MOON].longitude)
    phase = PHASES[lunar_phase(positions[B.SUN].longitude, positions[B.MOON].longitude)]
    lines = [
        f"Moon in {ZODIAC[moon_sign]}, {phase}",
        f"Sun in {ZODIAC[sign_of(positions[B.SUN].longitude)]}",
    ]
    if change is not None:
        first = moon_sign if change > window.middle else (moon_sign - 1) % 12
        lines.append(
            f"The Moon moves from {ZODIAC[first]} into {ZODIAC[(first + 1) % 12]} "
            f"at {window.clock(change)}"
        )
    retro = [b.value for b in _OTHERS if positions[b].retrograde]
    if retro:
        lines.append("Retrograde: " + ", ".join(retro))
    if day_aspects:
        lines.append(
            "The Moon's aspects: "
            + "; ".join(f"{a.aspect.value} {a.body.value} at {c}" for c, a in day_aspects)
        )
    majors = [
        f"{a.value} {aspect.value} {b.value}"
        for i, a in enumerate(_OTHERS)
        for b in _OTHERS[i + 1 :]
        if (aspect := aspect_within(positions[a].longitude, positions[b].longitude, 1.0))
    ]
    if majors:
        lines.append("Close aspects: " + "; ".join(majors))
    return tuple(lines)


def western_horoscope(
    day: dt.date,
    *,
    place: SkyPlace,
    ephemeris: Ephemeris,
    tropical: TropicalEphemeris,
    profile: CalculationProfile,
) -> DailyHoroscope:
    """``profile`` is used only for the sunrise that starts the day; nothing sidereal."""
    window = day_window(day, place, ephemeris, profile)
    positions = {
        **tropical.tropical_positions(window.start),
        B.MOON: tropical.tropical_positions(window.middle)[B.MOON],
    }

    def moon_sign_at(jd: float) -> int:
        return sign_of(tropical.tropical_positions(jd)[B.MOON].longitude)

    change = sign_change(moon_sign_at, window.start, window.end)
    day_aspects = [
        (window.clock(a.jd_ut), a) for a in moon_aspects(tropical, window.start, window.end)
    ]
    signs = []
    for reader, name in enumerate(ZODIAC):
        areas, rows, moon = read_sign(reader, positions, day_aspects)
        signs.append(
            SignHoroscope(
                slug=name.lower(),
                sign=name,
                name=name,
                dates=DATES[reader],
                headline=HEADLINE[areas[0].tone],
                tone=areas[0].tone,
                moon_house=moon,
                areas=areas,
                moon_moves=moon_moves(window, change, moon),
                planets=rows,
            )
        )
    return DailyHoroscope(
        system="western",
        date=day,
        date_label=date_label(day),
        reference=f"Sunrise at {place.label}, {window.clock(window.start)} IST",
        sky=_sky(positions, day_aspects, window, change),
        signs=tuple(signs),
    )
