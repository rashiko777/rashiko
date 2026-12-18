"""Ashtakoota (Guna Milan) marriage matching from the Moon of each person: eight kootas, 36 points.

Tables are data (``data/ashtakoota.yaml``, a named variant). The score is the classical raw score;
recognised exceptions (parihara) for Nadi, Bhakoot and Gana dosha are reported next to it, not
applied, because schools disagree on whether and how they change the score.
"""

from functools import cache
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from jyotish_engine.classical import DATA_DIR, Citation
from jyotish_engine.dignity import Relationship, natural_relationship, sign_lord
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.nakshatra import NAKSHATRA_COUNT, Nakshatra, nakshatra_position

_STRICT = ConfigDict(extra="forbid", frozen=True)

KootaName = Literal["Varna", "Vashya", "Tara", "Yoni", "Graha Maitri", "Gana", "Bhakoot", "Nadi"]
MAXIMUM: dict[str, float] = {
    "Varna": 1, "Vashya": 2, "Tara": 3, "Yoni": 4,
    "Graha Maitri": 5, "Gana": 6, "Bhakoot": 7, "Nadi": 8,
}  # fmt: skip


class _Halves(BaseModel):
    model_config = _STRICT
    first: str
    second: str


class _Varna(BaseModel):
    model_config = _STRICT
    order: tuple[str, ...]
    signs: dict[str, tuple[str, ...]]


class _Vashya(BaseModel):
    model_config = _STRICT
    groups: tuple[str, ...]
    signs: dict[str, str | _Halves]
    points: dict[str, tuple[float, ...]]


class _Yoni(BaseModel):
    model_config = _STRICT
    animals: tuple[str, ...]
    nakshatras: tuple[str, ...] = Field(min_length=NAKSHATRA_COUNT, max_length=NAKSHATRA_COUNT)
    points: dict[str, tuple[float, ...]]


class _Grouped(BaseModel):
    model_config = _STRICT
    groups: tuple[str, ...]
    nakshatras: tuple[str, ...] = Field(min_length=NAKSHATRA_COUNT, max_length=NAKSHATRA_COUNT)
    points: dict[str, tuple[float, ...]] = {}


class AshtakootaTable(BaseModel):
    model_config = _STRICT

    variant: str
    source: Citation
    varna: _Varna
    vashya: _Vashya
    yoni: _Yoni
    gana: _Grouped
    nadi: _Grouped

    @model_validator(mode="after")
    def _complete(self) -> "AshtakootaTable":
        for name, groups, points in (
            ("vashya", self.vashya.groups, self.vashya.points),
            ("yoni", self.yoni.animals, self.yoni.points),
            ("gana", self.gana.groups, self.gana.points),
        ):
            if set(points) != set(groups) or any(
                len(row) != len(groups) for row in points.values()
            ):
                raise ValueError(f"{name}: points must be a full {len(groups)}x{len(groups)} table")
        for name, groups, used in (
            ("yoni", self.yoni.animals, self.yoni.nakshatras),
            ("gana", self.gana.groups, self.gana.nakshatras),
            ("nadi", self.nadi.groups, self.nadi.nakshatras),
        ):
            if not set(used) <= set(groups):
                raise ValueError(f"{name}: unknown group in nakshatras")
        if {s for signs in self.varna.signs.values() for s in signs} != {r.english for r in Rashi}:
            raise ValueError("varna: every sign must have exactly one varna")
        return self


@cache
def ashtakoota_table() -> AshtakootaTable:
    data = yaml.safe_load((DATA_DIR / "ashtakoota.yaml").read_text(encoding="utf-8"))
    return AshtakootaTable.model_validate(data)


class MoonFacts(BaseModel):
    """What matching needs about one person: the Moon's sidereal position."""

    model_config = _STRICT

    sign: Rashi
    degree_in_sign: float
    nakshatra: Nakshatra
    pada: int

    @classmethod
    def from_longitude(cls, longitude: float) -> "MoonFacts":
        sign = Rashi.of(longitude)
        position = nakshatra_position(longitude)
        return cls(
            sign=sign,
            degree_in_sign=longitude % 360 - 30 * sign,
            nakshatra=position.nakshatra,
            pada=position.pada,
        )


class Koota(BaseModel):
    model_config = _STRICT

    name: KootaName
    points: float
    maximum: float
    groom: str
    """The groom's side of this koota (e.g. his gana), for showing the working."""
    bride: str


R = Relationship


class Parihara(BaseModel):
    model_config = _STRICT

    dosha: Literal["Nadi", "Bhakoot", "Gana"]
    reason: str


class Matching(BaseModel):
    model_config = _STRICT

    variant: str
    kootas: tuple[Koota, ...]
    total: float
    maximum: float = 36
    nadi_dosha: bool
    """Both Moons in the same Nadi (0 of 8)."""
    bhakoot_dosha: bool
    """The Moon signs are 2/12, 5/9 or 6/8 from each other (0 of 7)."""
    gana_dosha: bool
    """One Moon in a Rakshasa nakshatra and the other not (0 or 1 of 6)."""
    exceptions: tuple[Parihara, ...]
    """Classical exceptions (parihara) that apply; reported, not added to the score."""


class MoonQualities(BaseModel):
    """The koota qualities of one person's Moon (shown in a Kundli's birth summary)."""

    model_config = _STRICT

    varna: str
    vashya: str
    yoni: str
    gana: str
    nadi: str


def moon_qualities(moon: MoonFacts) -> MoonQualities:
    t = ashtakoota_table()
    return MoonQualities(
        varna=_varna(t, moon.sign),
        vashya=_vashya(t, moon),
        yoni=t.yoni.nakshatras[moon.nakshatra],
        gana=t.gana.nakshatras[moon.nakshatra],
        nadi=t.nadi.nakshatras[moon.nakshatra],
    )


# --------------------------------------------------------------------------- the eight kootas


def _varna(table: AshtakootaTable, sign: Rashi) -> str:
    return next(v for v, signs in table.varna.signs.items() if sign.english in signs)


def _vashya(table: AshtakootaTable, moon: MoonFacts) -> str:
    entry = table.vashya.signs[moon.sign.english]
    if isinstance(entry, _Halves):
        return entry.first if moon.degree_in_sign < 15 else entry.second
    return entry


def _cell(
    points: dict[str, tuple[float, ...]], groups: tuple[str, ...], bride: str, groom: str
) -> float:
    return points[bride][groups.index(groom)]


def _tara_points(count: int) -> float:
    """1.5 unless the count (1-27) falls on the 3rd, 5th or 7th tara (Vipat, Pratyak, Naidhana)."""
    remainder = count % 9 or 9
    return 0 if remainder in (3, 5, 7) else 1.5


def _maitri_points(groom_lord: Graha, bride_lord: Graha) -> float:
    if groom_lord is bride_lord:
        return 5
    pair = {
        natural_relationship(groom_lord, bride_lord),
        natural_relationship(bride_lord, groom_lord),
    }
    if pair == {R.FRIEND}:
        return 5
    if pair == {R.FRIEND, R.NEUTRAL}:
        return 4
    if pair == {R.NEUTRAL}:
        return 3
    if pair == {R.FRIEND, R.ENEMY}:
        return 1
    if pair == {R.NEUTRAL, R.ENEMY}:
        return 0.5
    return 0  # both enemies


BHAKOOT_POINTS: dict[frozenset[int], float] = {
    frozenset({1}): 7, frozenset({7}): 7, frozenset({3, 11}): 7, frozenset({4, 10}): 7,
    frozenset({2, 12}): 0, frozenset({5, 9}): 0, frozenset({6, 8}): 0,
}  # fmt: skip
"""Keyed by the two sign counts (bride to groom and groom to bride)."""


def _count(start: int, end: int, size: int) -> int:
    """Counting inclusively, as in jyotisha: the same place is 1."""
    return (end - start) % size + 1


def match(groom: MoonFacts, bride: MoonFacts) -> Matching:
    t = ashtakoota_table()
    kootas: list[Koota] = []

    def add(name: KootaName, points: float, groom_side: str, bride_side: str) -> None:
        kootas.append(Koota(name=name, points=points, maximum=MAXIMUM[name],
                            groom=groom_side, bride=bride_side))  # fmt: skip

    gv, bv = _varna(t, groom.sign), _varna(t, bride.sign)
    add("Varna", 1 if t.varna.order.index(gv) <= t.varna.order.index(bv) else 0, gv, bv)

    gs, bs = _vashya(t, groom), _vashya(t, bride)
    add("Vashya", _cell(t.vashya.points, t.vashya.groups, bs, gs), gs, bs)

    to_groom = _count(bride.nakshatra, groom.nakshatra, NAKSHATRA_COUNT)
    to_bride = _count(groom.nakshatra, bride.nakshatra, NAKSHATRA_COUNT)
    add("Tara", _tara_points(to_groom) + _tara_points(to_bride),
        f"{to_bride} from him to her", f"{to_groom} from her to him")  # fmt: skip

    gy, by = t.yoni.nakshatras[groom.nakshatra], t.yoni.nakshatras[bride.nakshatra]
    add("Yoni", _cell(t.yoni.points, t.yoni.animals, by, gy), gy, by)

    gl, bl = sign_lord(groom.sign), sign_lord(bride.sign)
    add("Graha Maitri", _maitri_points(gl, bl), gl.value, bl.value)

    gg, bg = t.gana.nakshatras[groom.nakshatra], t.gana.nakshatras[bride.nakshatra]
    add("Gana", _cell(t.gana.points, t.gana.groups, bg, gg), gg, bg)

    counts = frozenset({_count(bride.sign, groom.sign, 12), _count(groom.sign, bride.sign, 12)})
    bhakoot = BHAKOOT_POINTS[counts]
    add("Bhakoot", bhakoot, groom.sign.english, bride.sign.english)

    gn, bn = t.nadi.nakshatras[groom.nakshatra], t.nadi.nakshatras[bride.nakshatra]
    add("Nadi", 0 if gn == bn else 8, gn, bn)

    nadi_dosha, bhakoot_dosha = gn == bn, bhakoot == 0
    gana_dosha = (gg == "Rakshasa") != (bg == "Rakshasa")
    return Matching(
        variant=t.variant,
        kootas=tuple(kootas),
        total=sum(k.points for k in kootas),
        nadi_dosha=nadi_dosha,
        bhakoot_dosha=bhakoot_dosha,
        gana_dosha=gana_dosha,
        exceptions=(
            *_exceptions(groom, bride, nadi_dosha=nadi_dosha, bhakoot_dosha=bhakoot_dosha),
            *(_gana_exceptions(groom, bride) if gana_dosha else ()),
        ),
    )


def _exceptions(
    groom: MoonFacts, bride: MoonFacts, *, nadi_dosha: bool, bhakoot_dosha: bool
) -> tuple[Parihara, ...]:
    found: list[Parihara] = []
    if nadi_dosha:
        if groom.sign == bride.sign and groom.nakshatra != bride.nakshatra:
            found.append(Parihara(dosha="Nadi", reason="same Moon sign, different nakshatras"))
        if groom.nakshatra == bride.nakshatra and groom.sign != bride.sign:
            found.append(Parihara(dosha="Nadi", reason="same nakshatra, different Moon signs"))
        if groom.nakshatra == bride.nakshatra and groom.pada != bride.pada:
            found.append(Parihara(dosha="Nadi", reason="same nakshatra, different padas"))
    # Muhurta Chintamani 6.32 sets a bad bhakoot aside only when the nadi is clear (or its own fault
    # is set aside, 6.36).
    if bhakoot_dosha and (not nadi_dosha or found):
        gl, bl = sign_lord(groom.sign), sign_lord(bride.sign)
        if gl is bl:
            found.append(Parihara(dosha="Bhakoot", reason=f"both Moon signs ruled by {gl.value}"))
        elif {natural_relationship(gl, bl), natural_relationship(bl, gl)} == {Relationship.FRIEND}:
            reason = f"the sign lords {gl.value} and {bl.value} are friends"
            found.append(Parihara(dosha="Bhakoot", reason=reason))
        elif _friends(_navamsa_lord(groom), _navamsa_lord(bride)):
            reason = "the lords of the Moons' navamsas are friends, and the nadi is clear"
            found.append(Parihara(dosha="Bhakoot", reason=reason))
    return tuple(found)


def _friends(a: Graha, b: Graha) -> bool:
    """One and the same planet, or friends both ways."""
    return a is b or (
        {natural_relationship(a, b), natural_relationship(b, a)} == {Relationship.FRIEND}
    )


def _navamsa_lord(moon: MoonFacts) -> Graha:
    """The lord of the Moon's navamsa: each pada is one navamsa, counted from Aries."""
    return sign_lord(Rashi((moon.nakshatra * 4 + moon.pada - 1) % 12))


def _gana_exceptions(groom: MoonFacts, bride: MoonFacts) -> tuple[Parihara, ...]:
    """Muhurta Chintamani 6.33: no gana dosha when the lords of the two Moon signs, or of the two
    navamsas, are friends (or one and the same); 6.36: nor with the same Moon sign and different
    nakshatras."""
    pairs = (
        ("Moon signs", sign_lord(groom.sign), sign_lord(bride.sign)),
        ("Moons' navamsas", _navamsa_lord(groom), _navamsa_lord(bride)),
    )
    found: list[Parihara] = []
    if groom.sign == bride.sign:  # gana dosha already means different nakshatras
        found.append(Parihara(dosha="Gana", reason="same Moon sign, different nakshatras"))
    for what, a, b in pairs:
        if a is b:
            found.append(Parihara(dosha="Gana", reason=f"both {what} ruled by {a.value}"))
        elif {natural_relationship(a, b), natural_relationship(b, a)} == {Relationship.FRIEND}:
            reason = f"the lords of the {what}, {a.value} and {b.value}, are friends"
            found.append(Parihara(dosha="Gana", reason=reason))
    return tuple(found)
