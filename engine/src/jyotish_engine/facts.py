"""ChartFacts: every calculated fact for one birth, in one immutable, versioned result.

This is the contract between the engine and everything built on it (interpretation, reports, the
server). It is JSON-serialisable and carries what is needed to reproduce it: the input, the
calculation profile, the engine version and the schema version.

``as_of`` (the moment "now" for the report, e.g. the current dasha) is always passed in by the
caller; the engine never reads the clock.
"""

import datetime as dt
from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from jyotish_engine import __version__
from jyotish_engine.ashtakavarga import Ashtakavarga, build_ashtakavarga
from jyotish_engine.aspects import graha_aspects, rashi_aspects
from jyotish_engine.bhava import Bhavas, build_bhavas
from jyotish_engine.chrono import (
    BirthMoment,
    Fold,
    julian_day_ut,
    resolve_fixed_offset,
    resolve_local_time,
)
from jyotish_engine.combustion import is_combust
from jyotish_engine.dignity import PLANETS, Dignity, dignity
from jyotish_engine.domain import VARGA_DIVISIONS, Graha, Rashi
from jyotish_engine.ephemeris import Angles, BodyPosition, Ephemeris
from jyotish_engine.jaimini import Jaimini, build_jaimini
from jyotish_engine.panchanga import Panchanga, build_panchanga
from jyotish_engine.planet_table import PlanetTable, build_planet_table
from jyotish_engine.profile import CalculationProfile
from jyotish_engine.reference_charts import ReferenceChart, chandra_lagna, surya_lagna
from jyotish_engine.transits import Transits, build_transits
from jyotish_engine.varga import varga_sign
from jyotish_engine.varshaphal import AnnualChart, age_at, annual_chart
from jyotish_engine.vimshottari import (
    DashaOutOfRangeError,
    DashaPeriod,
    build_vimshottari,
    dasha_timescale,
)
from jyotish_engine.yogini import YoginiDasha, build_yogini

SCHEMA_VERSION: Final = 1
"""Bump when the shape of ChartFacts changes (stored snapshots record the version they used)."""

LAGNA: Final = "Lagna"
_FROZEN = ConfigDict(frozen=True, extra="forbid")

__all__ = ["SCHEMA_VERSION", "BirthInput", "ChartFacts", "VimshottariFacts", "build_chart_facts"]


class BirthInput(BaseModel):
    """Birth details as needed by the engine: no names, no free text."""

    model_config = _FROZEN

    local_date: dt.date
    local_time: dt.time
    latitude: float = Field(gt=-90, lt=90)
    longitude: float = Field(ge=-180, le=180)
    timezone: str | None = None
    """IANA time zone, e.g. "Asia/Kolkata" (preferred: handles historical and summer time)."""
    utc_offset: dt.timedelta | None = None
    """Fixed offset from UTC, when the time zone is given that way (e.g. by a reference chart)."""
    fold: Fold | None = None
    """For a time that occurs twice when clocks go back: 0 = first, 1 = second occurrence."""

    @model_validator(mode="after")
    def _one_time_zone_source(self) -> Self:
        if (self.timezone is None) == (self.utc_offset is None):
            raise ValueError("give exactly one of timezone or utc_offset")
        return self

    def moment(self) -> BirthMoment:
        if self.timezone is not None:
            return resolve_local_time(
                self.local_date, self.local_time, self.timezone, fold=self.fold
            )
        assert self.utc_offset is not None  # guaranteed by the validator
        return resolve_fixed_offset(self.local_date, self.local_time, self.utc_offset)


class VimshottariFacts(BaseModel):
    model_config = _FROZEN

    balance_lord: Graha
    balance_years: float
    mahadashas: tuple[DashaPeriod, ...]
    antardashas: tuple[DashaPeriod, ...]
    """All 81, in order."""
    pratyantardashas: tuple[DashaPeriod, ...] = ()
    """All 729, in order (third level)."""
    current: tuple[DashaPeriod, ...]
    """Maha, antar and pratyantar running at ``as_of``; empty without ``as_of`` or outside range."""


class ChartFacts(BaseModel):
    model_config = _FROZEN

    schema_version: int
    engine_version: str
    profile: CalculationProfile
    input: BirthInput
    birth: BirthMoment
    as_of: dt.datetime | None

    ayanamsa: float
    """Degrees between the tropical and sidereal zodiacs at birth (per the profile)."""
    angles: Angles
    planet_table: PlanetTable
    panchanga: Panchanga
    vargas: dict[int, dict[str, Rashi]]
    """Division -> body ("Lagna", "Sun".."Ketu") -> sign."""
    vargottama: dict[str, bool]
    dignity: dict[Graha, Dignity]
    """Sun..Saturn only."""
    combust: dict[Graha, bool]
    graha_aspects: dict[Graha, tuple[Graha, ...]]
    rashi_aspects: dict[Graha, tuple[Graha, ...]]
    bhavas: Bhavas
    bhava_of: dict[Graha, int]
    chandra_lagna: ReferenceChart
    surya_lagna: ReferenceChart
    ashtakavarga: Ashtakavarga
    vimshottari: VimshottariFacts
    yogini: YoginiDasha | None = None
    """Yogini dasha (36-year cycle) for 120 years from birth."""
    jaimini: Jaimini | None = None
    """Chara karakas, Arudha padas and the Karakamsha."""
    varshaphal: tuple[AnnualChart, ...] = ()
    """Annual (Tajika) charts from the year running at ``as_of``; only when asked for."""
    transits: Transits | None = None
    """Saturn, Jupiter, Rahu and Ketu through the signs for 100 years from birth, and Saturn's
    periods from the Moon (Sade Sati); only when asked for (``with_transits``)."""


def _vimshottari(
    moon: float,
    birth: BirthMoment,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    as_of: dt.datetime | None,
) -> VimshottariFacts:
    dasha = build_vimshottari(moon, dasha_timescale(birth.jd_ut, ephemeris, profile))
    antardashas = tuple(a for maha in dasha.mahadashas for a in dasha.subperiods(maha))
    pratyantardashas = tuple(p for antar in antardashas for p in dasha.subperiods(antar))
    current: tuple[DashaPeriod, ...] = ()
    if as_of is not None:
        try:
            current = tuple(dasha.active(julian_day_ut(as_of), depth=3))
        except DashaOutOfRangeError:
            current = ()
    return VimshottariFacts(
        balance_lord=dasha.balance_lord,
        balance_years=dasha.balance_years,
        mahadashas=dasha.mahadashas,
        antardashas=antardashas,
        pratyantardashas=pratyantardashas,
        current=current,
    )


def build_chart_facts(
    birth_input: BirthInput,
    profile: CalculationProfile,
    ephemeris: Ephemeris,
    *,
    as_of: dt.datetime | None = None,
    with_transits: bool = False,
    varshaphal_years: int = 0,
) -> ChartFacts:
    """Compute every fact for one birth. ``as_of`` must be timezone-aware when given."""
    if as_of is not None and as_of.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")

    birth = birth_input.moment()
    lat, lon = birth_input.latitude, birth_input.longitude
    positions = ephemeris.positions(birth.jd_ut, profile)
    angles = ephemeris.angles(birth.jd_ut, lat, lon, profile)

    longitudes = {LAGNA: angles.ascendant} | {g.value: p.longitude for g, p in positions.items()}
    vargas = {
        division: {
            body: varga_sign(longitude, division, profile.varga_method(division))
            for body, longitude in longitudes.items()
        }
        for division in VARGA_DIVISIONS
    }
    signs = vargas[1]
    graha_signs = {g: signs[g.value] for g in Graha}
    planet_signs = {g: graha_signs[g] for g in PLANETS}
    sun = positions[Graha.SUN].longitude
    bhavas = build_bhavas(angles, profile.bhava_system)

    return ChartFacts(
        schema_version=SCHEMA_VERSION,
        engine_version=__version__,
        profile=profile,
        input=birth_input,
        birth=birth,
        as_of=as_of,
        ayanamsa=ephemeris.ayanamsa(birth.jd_ut, profile),
        angles=angles,
        planet_table=build_planet_table(positions, angles.ascendant),
        panchanga=build_panchanga(birth, lat, lon, positions, ephemeris, profile),
        vargas=vargas,
        vargottama={body: vargas[9][body] is signs[body] for body in longitudes},
        dignity={g: dignity(g, positions[g].longitude, planet_signs) for g in PLANETS},
        combust={
            g: is_combust(g, p.longitude, sun, retrograde=p.retrograde)
            for g, p in positions.items()
        },
        graha_aspects=graha_aspects(graha_signs),
        rashi_aspects=rashi_aspects(graha_signs),
        bhavas=bhavas,
        bhava_of={g: bhavas.house_of(p.longitude) for g, p in positions.items()},
        chandra_lagna=chandra_lagna(signs),
        surya_lagna=surya_lagna(signs),
        ashtakavarga=build_ashtakavarga({ref: signs[ref] for ref in (*map(str, PLANETS), LAGNA)}),
        vimshottari=_vimshottari(positions[Graha.MOON].longitude, birth, ephemeris, profile, as_of),
        yogini=build_yogini(
            positions[Graha.MOON].longitude, dasha_timescale(birth.jd_ut, ephemeris, profile)
        ),
        jaimini=build_jaimini(
            {g: p.longitude for g, p in positions.items()},
            signs[LAGNA],
            {g: vargas[9][g.value] for g in Graha},
        ),
        transits=(
            build_transits(
                ephemeris,
                profile,
                signs[Graha.MOON.value],
                birth.jd_ut,
                fast_from_jd=None if as_of is None else julian_day_ut(as_of),
            )
            if with_transits
            else None
        ),
        varshaphal=_varshaphal(
            ephemeris,
            profile,
            birth_input,
            birth.jd_ut,
            positions,
            angles.ascendant,
            as_of,
            varshaphal_years,
        ),
    )


def _varshaphal(
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    birth_input: BirthInput,
    birth_jd: float,
    positions: dict[Graha, BodyPosition],
    lagna: float,
    as_of: dt.datetime | None,
    years: int,
) -> tuple[AnnualChart, ...]:
    if years <= 0 or as_of is None:
        return ()
    first = age_at(birth_jd, julian_day_ut(as_of))
    return tuple(
        annual_chart(
            ephemeris,
            profile,
            birth_jd=birth_jd,
            natal_sun=positions[Graha.SUN].longitude,
            natal_moon=positions[Graha.MOON].longitude,
            natal_lagna=lagna,
            latitude=birth_input.latitude,
            longitude=birth_input.longitude,
            age=age,
        )
        for age in range(first, first + years)
    )
