"""The free guna milan: the Ashtakoota score of two birth charts with each koota's working, Nadi and
Bhakoot dosha with the classical exceptions, and Mangal dosha on both sides. The same
calculation and wording as the Kundli Milan report (``reports/milan.yaml``); computed on request,
not stored."""

import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from jyotish_engine.ashtakoota import MoonFacts, match
from jyotish_engine.domain import Graha
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.facts import ChartFacts, build_chart_facts
from jyotish_engine.profile import CalculationProfile
from jyotish_interpret.chart import ChartView
from jyotish_server.db import Place
from jyotish_server.orders import OrderError
from jyotish_server.orders.requests import EARLIEST_BIRTH
from jyotish_server.orders.service import check_birth
from jyotish_server.reports.manglik import manglik_check
from jyotish_server.reports.milan import milan_config

_FROZEN = ConfigDict(frozen=True)


class BirthIn(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    birth_date: dt.date
    birth_time: dt.time
    geonames_id: int = Field(gt=0)
    fold: Literal[0, 1] | None = None

    @field_validator("birth_date")
    @classmethod
    def _supported_date(cls, value: dt.date) -> dt.date:
        if value < EARLIEST_BIRTH:
            raise ValueError(f"birth dates before {EARLIEST_BIRTH.year} are not supported")
        return value

    @field_validator("birth_time")
    @classmethod
    def _naive_time(cls, value: dt.time) -> dt.time:
        if value.tzinfo is not None:
            raise ValueError("give the local clock time without a time zone")
        return value.replace(microsecond=0)


class MilanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    groom: BirthIn
    bride: BirthIn


class KootaOut(BaseModel):
    model_config = _FROZEN

    name: str
    about: str
    groom: str
    bride: str
    points: float
    maximum: float


class MilanSide(BaseModel):
    model_config = _FROZEN

    place: str
    moon_sign: str
    nakshatra: str
    manglik: bool


class MilanScore(BaseModel):
    model_config = _FROZEN

    total: float
    maximum: float
    band_label: str
    band_text: str
    kootas: tuple[KootaOut, ...]
    doshas: tuple[str, ...]
    exceptions_intro: str
    exceptions: tuple[str, ...]
    mangal: str
    groom: MilanSide
    bride: MilanSide


def _facts(
    session: Session,
    person: BirthIn,
    role: str,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    now: dt.datetime,
) -> tuple[Place, ChartFacts]:
    place = session.get(Place, person.geonames_id)
    if place is None:
        raise OrderError("unknown_place", f"Please choose the {role}'s birth place from the list.")
    birth = check_birth(person.birth_date, person.birth_time, person.fold, place, now)
    return place, build_chart_facts(birth, profile, ephemeris)


def _side(place: Place, facts: ChartFacts) -> MilanSide:
    moon = facts.planet_table.planets[Graha.MOON]
    return MilanSide(
        place=place.label,
        moon_sign=f"{moon.rashi.english} ({moon.rashi.sanskrit})",
        nakshatra=f"{moon.nakshatra.english}, pada {moon.pada}",
        manglik=manglik_check(ChartView.from_facts(facts)).present,
    )


def guna_milan(
    session: Session,
    request: MilanRequest,
    *,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    now: dt.datetime,
) -> MilanScore:
    config = milan_config()
    g_place, groom = _facts(session, request.groom, "groom", ephemeris, profile, now)
    b_place, bride = _facts(session, request.bride, "bride", ephemeris, profile, now)
    result = match(
        MoonFacts.from_longitude(groom.planet_table.planets[Graha.MOON].longitude),
        MoonFacts.from_longitude(bride.planet_table.planets[Graha.MOON].longitude),
    )
    band = [b for b in config.bands if result.total >= b.start][-1]
    sides = _side(g_place, groom), _side(b_place, bride)
    with_mangal = [
        name for name, side in zip(("The groom", "The bride"), sides, strict=True) if side.manglik
    ]
    mangal = (
        config.mangal.both
        if len(with_mangal) == 2
        else config.mangal.one.format(name=with_mangal[0])
        if with_mangal
        else config.mangal.none
    )
    return MilanScore(
        total=result.total,
        maximum=result.maximum,
        band_label=band.label,
        band_text=band.text,
        kootas=tuple(
            KootaOut(
                name=k.name,
                about=config.kootas[k.name].about,
                groom=k.groom,
                bride=k.bride,
                points=k.points,
                maximum=k.maximum,
            )
            for k in result.kootas
        ),
        doshas=tuple(
            text
            for flag, text in (
                (result.nadi_dosha, config.nadi_dosha),
                (result.bhakoot_dosha, config.bhakoot_dosha),
                (result.gana_dosha, config.gana_dosha),
            )
            if flag
        ),
        exceptions_intro=config.exceptions_intro,
        exceptions=tuple(f"{e.dosha} dosha: {e.reason}" for e in result.exceptions),
        mangal=mangal,
        groom=sides[0],
        bride=sides[1],
    )
