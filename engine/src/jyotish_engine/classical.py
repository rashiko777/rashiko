"""Classical data tables, loaded from cited YAML files in ``jyotish_engine/data/``.

Tables are validated when loaded and cached; they are immutable for the life of the process.
"""

from functools import cache
from pathlib import Path
from typing import Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from jyotish_engine.domain import Graha, Rashi

DATA_DIR = Path(__file__).parent / "data"
_STRICT = ConfigDict(extra="forbid", frozen=True)


class Citation(BaseModel):
    """Where a rule or table comes from."""

    model_config = _STRICT

    text: str
    chapter: str
    verse: str | None = None
    translator: str | None = None
    edition: str | None = None
    note: str | None = None


class DashaPeriod(BaseModel):
    model_config = _STRICT

    lord: Graha
    years: int = Field(gt=0)


class VimshottariTable(BaseModel):
    model_config = _STRICT

    source: Citation
    periods: tuple[DashaPeriod, ...]

    @property
    def total_years(self) -> int:
        return sum(p.years for p in self.periods)

    @model_validator(mode="after")
    def _check(self) -> Self:
        lords = [p.lord for p in self.periods]
        if sorted(lords) != sorted(Graha):
            raise ValueError("Vimshottari table must list each of the 9 grahas exactly once")
        if self.total_years != 120:
            raise ValueError(f"Vimshottari periods must total 120 years, got {self.total_years}")
        return self


ASHTAKAVARGA_PLANETS: tuple[Graha, ...] = (
    Graha.SUN,
    Graha.MOON,
    Graha.MARS,
    Graha.MERCURY,
    Graha.JUPITER,
    Graha.VENUS,
    Graha.SATURN,
)
"""Planets that have an ashtakavarga (the nodes do not)."""
ASHTAKAVARGA_REFERENCES: tuple[str, ...] = (*(g.value for g in ASHTAKAVARGA_PLANETS), "Lagna")


class AshtakavargaTable(BaseModel):
    model_config = _STRICT

    source: Citation
    totals: dict[Graha, int]
    tables: dict[Graha, dict[str, tuple[int, ...]]]
    """planet -> reference ("Sun".."Saturn", "Lagna") -> houses (1-12) giving a bindu."""

    def total(self, planet: Graha) -> int:
        return sum(len(houses) for houses in self.tables[planet].values())

    @model_validator(mode="after")
    def _check(self) -> Self:
        if set(self.tables) != set(ASHTAKAVARGA_PLANETS):
            raise ValueError("ashtakavarga tables must cover exactly Sun..Saturn")
        for planet, rows in self.tables.items():
            if tuple(rows) != ASHTAKAVARGA_REFERENCES:
                raise ValueError(f"{planet}: references must be {ASHTAKAVARGA_REFERENCES} in order")
            for ref, houses in rows.items():
                if sorted(set(houses)) != list(houses) or not all(1 <= h <= 12 for h in houses):
                    raise ValueError(f"{planet}/{ref}: houses must be unique, sorted, 1-12")
            if self.total(planet) != self.totals[planet]:
                raise ValueError(
                    f"{planet}: table gives {self.total(planet)} bindus, text says "
                    f"{self.totals[planet]}"
                )
        return self


class Exaltation(BaseModel):
    model_config = _STRICT

    sign: Rashi
    deep: float = Field(ge=0, lt=30)
    """Degree of deepest exaltation (deepest debilitation is the same degree, opposite sign)."""
    until: float = Field(default=30, gt=0, le=30)
    """End of the exalted zone within the sign; the whole sign unless the text splits it."""

    @field_validator("sign", mode="before")
    @classmethod
    def _sign(cls, value: object) -> object:
        return Rashi.from_name(value) if isinstance(value, str) else value


class Zone(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)

    sign: Rashi
    start: float = Field(alias="from", ge=0, lt=30)
    end: float = Field(alias="to", gt=0, le=30)

    @field_validator("sign", mode="before")
    @classmethod
    def _sign(cls, value: object) -> object:
        return Rashi.from_name(value) if isinstance(value, str) else value

    def contains(self, sign: Rashi, deg: float) -> bool:
        return sign is self.sign and self.start <= deg < self.end


class NaturalRelationships(BaseModel):
    model_config = _STRICT

    friends: tuple[Graha, ...]
    neutral: tuple[Graha, ...]
    enemies: tuple[Graha, ...]


class DignityTable(BaseModel):
    model_config = _STRICT

    source: Citation
    exaltation: dict[Graha, Exaltation]
    moolatrikona: dict[Graha, Zone]
    own_signs: dict[Graha, tuple[Rashi, ...]]
    natural_relationships: dict[Graha, NaturalRelationships]
    temporal_friend_houses: tuple[int, ...]

    @field_validator("own_signs", mode="before")
    @classmethod
    def _signs(cls, value: object) -> object:
        if not isinstance(value, dict):
            return value
        return {
            k: [Rashi.from_name(s) if isinstance(s, str) else s for s in v]
            for k, v in value.items()
        }

    @model_validator(mode="after")
    def _check(self) -> Self:
        planets = set(ASHTAKAVARGA_PLANETS)
        for name in ("exaltation", "moolatrikona", "own_signs", "natural_relationships"):
            if set(getattr(self, name)) != planets:
                raise ValueError(f"{name} must cover exactly Sun..Saturn")
        owned = sorted(s for signs in self.own_signs.values() for s in signs)
        if owned != list(Rashi):
            raise ValueError("every sign must have exactly one owner")
        for planet, rel in self.natural_relationships.items():
            listed = [*rel.friends, *rel.neutral, *rel.enemies]
            if sorted(listed) != sorted(planets - {planet}):
                raise ValueError(f"{planet}: relationships must list the other six planets once")
        for planet, zone in self.moolatrikona.items():
            if zone.start >= zone.end:
                raise ValueError(f"{planet}: moolatrikona zone is empty")
        houses = self.temporal_friend_houses
        if sorted(set(houses)) != list(houses) or not all(1 <= h <= 12 for h in houses):
            raise ValueError("temporal_friend_houses must be unique, sorted, 1-12")
        return self


class CombustionOrb(BaseModel):
    model_config = _STRICT

    direct: float = Field(gt=0, lt=180)
    retrograde: float | None = Field(default=None, gt=0, lt=180)


class CombustionTable(BaseModel):
    model_config = _STRICT

    source: Citation
    orbs: dict[Graha, CombustionOrb]

    @model_validator(mode="after")
    def _check(self) -> Self:
        never = {Graha.SUN, Graha.RAHU, Graha.KETU} & set(self.orbs)
        if never:
            raise ValueError(f"{sorted(never)} cannot be combust")
        return self


class AspectTable(BaseModel):
    model_config = _STRICT

    source: Citation
    houses: dict[Graha, tuple[int, ...]]
    """planet -> houses (counted from its own sign) it fully aspects."""

    @model_validator(mode="after")
    def _check(self) -> Self:
        if set(self.houses) != set(ASHTAKAVARGA_PLANETS):
            raise ValueError("aspect houses must cover exactly Sun..Saturn")
        for planet, houses in self.houses.items():
            if sorted(set(houses)) != list(houses) or not all(2 <= h <= 12 for h in houses):
                raise ValueError(f"{planet}: aspect houses must be unique, sorted, 2-12")
            if 7 not in houses:
                raise ValueError(f"{planet}: every planet aspects the 7th house")
        return self


def _load(name: str) -> object:
    return yaml.safe_load((DATA_DIR / name).read_text(encoding="utf-8"))


@cache
def vimshottari_table() -> VimshottariTable:
    """The Vimshottari lords and years (also the nakshatra-lord order)."""
    return VimshottariTable.model_validate(_load("vimshottari.yaml"))


@cache
def ashtakavarga_table() -> AshtakavargaTable:
    """Parashari bhinnashtakavarga tables, validated against the classical per-planet totals."""
    return AshtakavargaTable.model_validate(_load("ashtakavarga.yaml"))


@cache
def dignity_table() -> DignityTable:
    """Exaltation, moolatrikona, own signs and natural relationships (Parashari)."""
    return DignityTable.model_validate(_load("dignity.yaml"))


@cache
def combustion_table() -> CombustionTable:
    """Combustion orbs in degrees from the Sun."""
    return CombustionTable.model_validate(_load("combustion.yaml"))


@cache
def aspect_table() -> AspectTable:
    """Houses each planet fully aspects (Parashari graha drishti)."""
    return AspectTable.model_validate(_load("aspects.yaml"))
