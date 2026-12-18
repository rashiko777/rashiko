"""The Vedic Moon sign horoscope: Chandra gochara from each janma rashi, with vedha and
Chandrashtama, scored into five areas (docs/specs/daily-horoscope.md §3).

Sidereal positions at sunrise over Ujjain. The general outlook is the Rule Studio's
``transit-moon-N`` reading; the areas' texts and the planets' lines are in ``vedic.yaml``.
"""

import datetime as dt
from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Final

import yaml
from pydantic import BaseModel, ConfigDict, model_validator

from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.ephemeris import BodyPosition, Ephemeris
from jyotish_engine.nakshatra import nakshatra_position
from jyotish_engine.panchanga import tithi_of
from jyotish_engine.profile import CalculationProfile
from jyotish_engine.transits import house_from
from jyotish_interpret.periods import TRANSIT_PLANETS, transit_text
from jyotish_server.orders.catalog import SkyPlace
from jyotish_server.tools.horoscope.common import (
    AREA_TITLE,
    AREAS,
    HEADLINE,
    Area,
    AreaKey,
    Background,
    DailyHoroscope,
    Factor,
    PlanetRow,
    SignHoroscope,
    date_label,
    day_window,
    moon_moves,
    ordinal,
    score,
    sign_change,
    strongest,
    tone_of,
)

GOOD_HOUSES: Final[dict[Graha, frozenset[int]]] = {
    Graha.SUN: frozenset({3, 6, 10, 11}),
    Graha.MOON: frozenset({1, 3, 6, 7, 10, 11}),
    Graha.MARS: frozenset({3, 6, 11}),
    Graha.MERCURY: frozenset({2, 4, 6, 8, 10, 11}),
    Graha.JUPITER: frozenset({2, 5, 7, 9, 11}),
    Graha.VENUS: frozenset({1, 2, 3, 4, 5, 8, 9, 11, 12}),
    Graha.SATURN: frozenset({3, 6, 11}),
    Graha.RAHU: frozenset({3, 6, 11}),  # like Saturn
    Graha.KETU: frozenset({3, 6, 11}),  # like Mars
}
"""Narasimha Rao, tables 53-59: the favourable houses from the janma rashi (spec §3.2)."""

VEDHA: Final[dict[Graha, dict[int, int]]] = {
    Graha.SUN: {3: 9, 6: 12, 10: 4, 11: 5},
    Graha.MOON: {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8},
    Graha.MARS: {3: 12, 6: 9, 11: 5},
    Graha.MERCURY: {2: 5, 4: 3, 6: 9, 8: 1, 10: 8, 11: 12},
    Graha.JUPITER: {2: 12, 5: 4, 7: 3, 9: 10, 11: 8},
    Graha.VENUS: {1: 8, 2: 7, 3: 1, 4: 10, 5: 9, 8: 5, 9: 11, 11: 3, 12: 6},
    Graha.SATURN: {3: 12, 6: 9, 11: 5},
}
"""Phaladeepika 26: favourable house → its vedha (obstruction) house (spec §3.3). Muhurta Chintamani
4.1-3 agrees; the textbook's table 63 has Venus 11/6 and 12/3 instead."""

NO_VEDHA_BETWEEN: Final = (
    frozenset({Graha.SUN, Graha.SATURN}),
    frozenset({Graha.MOON, Graha.MERCURY}),
)
"""Father and son do not obstruct each other."""

WEIGHTS: Final[dict[AreaKey, dict[Graha, int]]] = {
    "general": {Graha.MOON: 3, Graha.SUN: 1, Graha.JUPITER: 1, Graha.SATURN: 1},
    "career": {Graha.MOON: 2, Graha.SUN: 2, Graha.SATURN: 2, Graha.MERCURY: 1, Graha.MARS: 1},
    "finance": {Graha.MOON: 2, Graha.JUPITER: 2, Graha.VENUS: 2, Graha.MERCURY: 1},
    "relationships": {Graha.MOON: 2, Graha.VENUS: 3, Graha.JUPITER: 1, Graha.MARS: 1},
    "health": {Graha.MOON: 2, Graha.MARS: 2, Graha.SUN: 1, Graha.SATURN: 1},
}
"""Spec §3.4."""

_HOUSES = tuple(range(1, 13))


class VedicTexts(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    areas: dict[AreaKey, dict[int, str]]
    """Career, finance, relationships and health by the Moon's house (the general outlook is the
    Rule Studio's ``transit-moon-N``)."""
    planets: dict[Graha, dict[int, str]]
    """One line per planet per house from the janma rashi, for the "why" lines."""

    @model_validator(mode="after")
    def _complete(self) -> "VedicTexts":
        if set(self.areas) != set(AREAS) - {"general"}:
            raise ValueError("areas: career, finance, relationships and health are needed")
        if set(self.planets) != set(Graha) - {Graha.MOON}:
            raise ValueError("planets: every graha but the Moon is needed")
        for table in (*self.areas.values(), *self.planets.values()):
            if tuple(sorted(table)) != _HOUSES:
                raise ValueError("every table needs houses 1 to 12")
        return self


@cache
def vedic_texts() -> VedicTexts:
    with (Path(__file__).parent / "vedic.yaml").open(encoding="utf-8") as handle:
        return VedicTexts.model_validate(yaml.safe_load(handle))


def obstructions(planet: Graha, house: int, houses: Mapping[Graha, int]) -> tuple[Graha, ...]:
    """The planets in the vedha house of ``planet``'s favourable ``house`` (spec §3.3)."""
    vedha = VEDHA.get(planet, {}).get(house)
    if vedha is None:
        return ()
    return tuple(
        other
        for other, other_house in houses.items()
        if other_house == vedha
        and other is not planet
        and other in VEDHA  # the nodes neither cause nor receive vedha
        and frozenset({planet, other}) not in NO_VEDHA_BETWEEN
    )


def planet_value(planet: Graha, houses: Mapping[Graha, int]) -> tuple[int, tuple[Graha, ...]]:
    """+1 favourable, 0 favourable but obstructed, -1 unfavourable; and the obstructing planets."""
    house = houses[planet]
    if house not in GOOD_HOUSES[planet]:
        return -1, ()
    blocked = obstructions(planet, house, houses)
    return (0, blocked) if blocked else (1, ())


def _why(planet: Graha, house: int, blocked: tuple[Graha, ...], houses: Mapping[Graha, int]) -> str:
    line = f"{planet.value} in your {ordinal(house)}: {vedic_texts().planets[planet][house]}"
    if blocked:
        by = " and ".join(f"{b.value} in your {ordinal(houses[b])}" for b in blocked)
        verb = "obstruct" if len(blocked) > 1 else "obstructs"
        line = line.rstrip(".") + f", though {by} {verb} it (vedha)."
    return line


def read_sign(
    reader: Rashi, positions: Mapping[Graha, BodyPosition], texts: Mapping[str, str]
) -> tuple[tuple[Area, ...], tuple[PlanetRow, ...], int]:
    houses = {g: house_from(Rashi.of(p.longitude), reader) for g, p in positions.items()}
    values = {g: planet_value(g, houses) for g in Graha}
    moon = houses[Graha.MOON]
    areas = []
    for key in AREAS:
        factors = [
            Factor(
                name=planet.value,
                weight=weight,
                value=values[planet][0],
                why=None
                if planet is Graha.MOON  # the Moon's house is the area's own text
                else _why(planet, houses[planet], values[planet][1], houses),
                noted=bool(values[planet][1]),
            )
            for planet, weight in WEIGHTS[key].items()
        ]
        value = score(factors)
        tone = "careful" if key == "general" and moon == 8 else tone_of(value)
        text = (
            transit_text(Graha.MOON, moon, texts)
            if key == "general"
            else vedic_texts().areas[key][moon]
        )
        areas.append(
            Area(
                key=key,
                title=AREA_TITLE[key],
                tone=tone,
                score=round(value, 2),
                text=text,
                why=strongest(factors, tone),
            )
        )
    rows = tuple(
        PlanetRow(
            body=g.value,
            sign=f"{Rashi.of(positions[g].longitude).english} "
            f"({Rashi.of(positions[g].longitude).sanskrit})",
            house=houses[g],
            status=(
                "favourable"
                if values[g][0] == 1
                else f"obstructed by {', '.join(b.value for b in values[g][1])} (vedha)"
                if values[g][1]
                else "unfavourable"
            ),
            retrograde=positions[g].retrograde and g not in (Graha.RAHU, Graha.KETU),
        )
        for g in Graha
    )
    return tuple(areas), rows, moon


def vedic_horoscope(
    day: dt.date,
    *,
    place: SkyPlace,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    texts: Mapping[str, str],
) -> DailyHoroscope:
    window = day_window(day, place, ephemeris, profile)
    positions = {
        **ephemeris.positions(window.start, profile),
        Graha.MOON: ephemeris.position(window.middle, Graha.MOON, profile),
    }
    moon_sign = Rashi.of(positions[Graha.MOON].longitude)

    def sign_at(jd: float) -> int:
        return int(Rashi.of(ephemeris.position(jd, Graha.MOON, profile).longitude))

    change = sign_change(sign_at, window.start, window.end)

    signs = []
    for reader in Rashi:
        areas, rows, moon = read_sign(reader, positions, texts)
        signs.append(
            SignHoroscope(
                slug=reader.english.lower(),
                sign=reader.english,
                name=reader.sanskrit,
                headline="Chandrashtama: a day to go gently"
                if moon == 8
                else HEADLINE[areas[0].tone],
                tone=areas[0].tone,
                moon_house=moon,
                chandrashtama=moon == 8,
                areas=areas,
                moon_moves=moon_moves(window, change, moon),
                planets=rows,
                background=tuple(
                    Background(
                        planet=p.value,
                        sign=Rashi.of(positions[p].longitude).english,
                        house=house_from(Rashi.of(positions[p].longitude), reader),
                        text=transit_text(
                            p, house_from(Rashi.of(positions[p].longitude), reader), texts
                        ),
                    )
                    for p in TRANSIT_PLANETS
                ),
            )
        )
    at_sunrise = ephemeris.positions(window.start, profile)
    moon_lon = at_sunrise[Graha.MOON].longitude
    star = nakshatra_position(moon_lon)
    sky = [
        f"Moon in {moon_sign.sanskrit} ({moon_sign.english})",
        f"At sunrise: {star.nakshatra.english} nakshatra pada {star.pada}, "
        f"{tithi_of(at_sunrise[Graha.SUN].longitude, moon_lon).display}",
    ]
    if change is not None:
        first = Rashi.of(moon_lon)
        after = Rashi((int(first) + 1) % 12)
        sky.append(
            f"The Moon moves from {first.sanskrit} into {after.sanskrit} at {window.clock(change)}"
        )
    return DailyHoroscope(
        system="vedic",
        date=day,
        date_label=date_label(day),
        reference=f"Sunrise at {place.label}, {window.clock(window.start)} IST",
        sky=tuple(sky),
        signs=tuple(signs),
    )
