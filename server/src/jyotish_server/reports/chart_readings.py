"""Texts for readings composed from the chart (``chart_readings.yaml``): the sign on each house,
each planet's aspects, the nakshatras' deities and symbols, the padas and Saturn's phases."""

from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.dignity import Relationship, debilitation_sign, natural_relationship, sign_lord
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.nakshatra import Nakshatra

_FROZEN = ConfigDict(frozen=True, extra="forbid")


class NakshatraProfile(BaseModel):
    model_config = _FROZEN

    deity: str
    symbol: str
    nature: str
    text: str


class SaturnPhases(BaseModel):
    model_config = _FROZEN

    rising: str
    peak: str
    setting: str
    kantaka: str
    ashtama: str
    in_house: str


class VargaText(BaseModel):
    model_config = _FROZEN

    name: str
    focus: str
    intro: str


class HouseKinds(BaseModel):
    model_config = _FROZEN

    angle: str
    trine: str
    lagna: str
    gain: str
    effort: str
    difficult: str

    def of(self, house: int) -> str:
        if house == 1:
            return self.lagna
        if house in (4, 7, 10):
            return self.angle
        if house in (5, 9):
            return self.trine
        if house in (2, 11):
            return self.gain
        if house == 3:
            return self.effort
        return self.difficult


class DignityTexts(BaseModel):
    model_config = _FROZEN

    exalted: str
    own: str
    friend: str
    neutral: str
    enemy: str
    debilitated: str
    vargottama: str


class ChartReadings(BaseModel):
    model_config = _FROZEN

    house_topics: dict[int, str]
    sign_on_house: dict[str, str]
    aspect: dict[Graha, str]
    aspect_intro: str
    nakshatras: dict[str, NakshatraProfile]
    pada: dict[str, str]
    saturn_phases: SaturnPhases
    vargas: dict[int, VargaText]
    house_kind: HouseKinds
    dignity: DignityTexts
    planet_nature: dict[Graha, str]


def _flat(text: str) -> str:
    return " ".join(text.split())


@cache
def chart_readings() -> ChartReadings:
    path = Path(__file__).parent / "chart_readings.yaml"
    r = ChartReadings.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    signs = {s.english for s in Rashi}
    if set(r.house_topics) != set(range(1, 13)):
        raise ValueError("chart_readings.yaml needs every house")
    if set(r.sign_on_house) != signs or set(r.pada) != signs:
        raise ValueError("chart_readings.yaml needs every sign")
    if set(r.aspect) != set(Graha) or set(r.planet_nature) != set(Graha):
        raise ValueError("chart_readings.yaml needs every planet")
    if not {2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60} <= set(r.vargas):
        raise ValueError("chart_readings.yaml needs the sixteen divisions")
    if set(r.nakshatras) != {n.english for n in Nakshatra}:
        raise ValueError("chart_readings.yaml needs every nakshatra")
    return r


def ordinal(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def sign_on_house(house: int, sign: Rashi) -> str:
    r = chart_readings()
    return (
        f"With {sign.english} on your {ordinal(house)} house, {r.house_topics[house]} are handled "
        f"{_flat(r.sign_on_house[sign.english])}"
    )


def aspect_text(planet: Graha, house: int) -> str:
    r = chart_readings()
    name = f"the {planet.value}" if planet in (Graha.SUN, Graha.MOON) else planet.value
    who = name[0].upper() + name[1:]
    return (
        f"{who}'s aspect on your {ordinal(house)} house brings {r.aspect[planet]} to "
        f"{r.house_topics[house]}."
    )


def nakshatra_text(nakshatra: Nakshatra) -> str:
    p = chart_readings().nakshatras[nakshatra.english]
    return (
        f"{nakshatra.english} is ruled by {p.deity}; its symbol is {p.symbol}, and it is counted "
        f"among the {p.nature} nakshatras. {_flat(p.text)}"
    )


def pada_text(pada: int, navamsa: Rashi) -> str:
    return f"Pada {pada}. {chart_readings().pada[navamsa.english]}"


def _the(g: Graha) -> str:
    return f"the {g.value}" if g in (Graha.SUN, Graha.MOON) else g.value


def _cap(text: str) -> str:
    return text[0].upper() + text[1:]


def sign_dignity(planet: Graha, sign: Rashi) -> str:
    """How a planet sits in a sign, from the sign alone (for divisional charts)."""
    d = chart_readings().dignity
    if planet in (Graha.RAHU, Graha.KETU):
        return ""
    fall = debilitation_sign(planet)
    if sign is fall:
        return d.debilitated
    if sign is Rashi((int(fall) + 6) % 12):
        return d.exalted
    lord = sign_lord(sign)
    if lord is planet:
        return d.own
    relation = natural_relationship(planet, lord)
    if relation in (Relationship.FRIEND, Relationship.GREAT_FRIEND):
        return d.friend
    if relation in (Relationship.ENEMY, Relationship.GREAT_ENEMY):
        return d.enemy
    return d.neutral


def varga_planet_text(
    planet: Graha, division: int, house: int, sign: Rashi, birth_sign: Rashi
) -> str:
    r = chart_readings()
    v = r.vargas[division]
    short = v.name.split(" (")[1].rstrip(")")
    parts = [
        f"{_cap(_the(planet))} is in the {ordinal(house)} house of your {short} ({sign.english}), "
        f"{r.house_kind.of(house)}.",
        sign_dignity(planet, sign),
        r.dignity.vargottama if division != 1 and sign is birth_sign else "",
        f"Here it lends its {r.planet_nature[planet]} to {v.focus}.",
    ]
    return " ".join(p for p in parts if p)


def varga_lagna_text(division: int, lagna: Rashi, lord_house: int, lord_sign: Rashi) -> str:
    r = chart_readings()
    v = r.vargas[division]
    short = v.name.split(" (")[1].rstrip(")")
    lord = sign_lord(lagna)
    return (
        f"The Lagna of your {short} is {lagna.english}, ruled by {_the(lord)}. {_cap(_the(lord))} "
        f"sits in the {ordinal(lord_house)} house of the {short} ({lord_sign.english}), "
        f"{r.house_kind.of(lord_house)}. The Lagna lord's position is the first thing read in any "
        f"chart; here it sets the tone for {v.focus}."
    )
