"""Report definitions loaded from YAML next to this module (content, not code)."""

import datetime as dt
from functools import cache
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from jyotish_engine.domain import VARGA_DIVISIONS, Graha
from jyotish_interpret.rules import Domain

_HERE = Path(__file__).parent
_STRICT = ConfigDict(extra="forbid", frozen=True)


class ChartSpec(BaseModel):
    model_config = _STRICT

    division: int = Field(ge=1)
    title: str
    label: str | None = None
    """Text in the middle of the drawing (South Indian style); defaults to the title."""
    reference: str = "Lagna"
    degrees: bool = False
    note: str | None = None
    """Printed under a divisional chart, e.g. why an optional chart is included."""


class KundliConfig(BaseModel):
    model_config = _STRICT

    id: str
    title: str
    charts: tuple[ChartSpec, ...]
    divisional_charts: tuple[ChartSpec, ...] = ()
    """Drawn smaller, several to a row."""
    key_vargas: tuple[int, ...]
    antardasha_tables: int = Field(ge=0, le=9)
    # Brihat (complete) Kundli sections; the Detailed Horoscope leaves them off.
    avakhada: bool = False
    """The traditional birth summary (avakhada chakra)."""
    friendships: bool = False
    manglik: bool = False
    """The Mangal dosha (Manglik) check, with its working."""
    jaimini: bool = False
    """Chara karakas, Arudha padas and the Karakamsha."""
    sade_sati: bool = False
    """Saturn's periods from the Moon (Sade Sati, dhaiya); needs the chart's transits."""
    year_ahead: bool = False
    """The coming twelve months: dasha periods and transits with readings."""
    jaimini_readings: bool = False
    """The chara karakas, Karakamsha, Arudha Lagna and Upapada, read."""
    shadbala: bool = False
    """The six strengths of each planet, with a reading (engine not yet verified against JH)."""
    ashtakavarga_readings: bool = False
    """Each planet's Ashtakavarga read, with its prastara table."""
    pratyantar_readings: bool = False
    """The pratyantars of every sub-period of the running main period, read."""
    yogini_readings: bool = False
    """Each Yogini main period from birth, read, with the sub-periods of the running one."""
    months: int = Field(default=0, ge=0, le=12)
    """Month by month: the faster planets from the Moon sign, for this many calendar months."""
    varshaphal_years: int = Field(default=0, ge=0, le=10)
    """Annual (Tajika) charts with readings, from the year running now (the facts must carry
    at least this many)."""
    timeline_years: int = Field(default=0, ge=0, le=30)
    """A year-by-year timeline of this many years, with readings (Life + Timeline)."""
    transit_years: int = Field(default=0, ge=0, le=30)
    """A table of the slow planets' sign changes for this many years (0 = none)."""
    ashtakavarga_charts: bool = False
    all_antardashas: bool = False
    """Sub-periods of every main period, from birth (instead of ``antardasha_tables``)."""
    pratyantar_mahadashas: int = Field(default=0, ge=0, le=9)
    """Third-level tables for the running main period and the ones after it."""
    dasha_readings: bool = False
    """A reading for the running mahadasha and every later one, with all their sub-periods."""
    yogini_tables: int = Field(default=0, ge=0, le=9)
    """0 = no Yogini dasha; n = main periods plus sub-periods of n of them."""
    time_unsure_note: str
    time_unknown_note: str = (
        "You told us the birth time is not known, so this report is made for 12:00 noon and leaves "
        "out everything that depends on the time: the Lagna and houses, the divisional charts, the "
        "dasha periods, Ashtakavarga and the readings based on them. What remains rests on the "
        "planets' signs and your Moon sign, which change slowly enough to be reliable for most "
        "births. If you find your birth time later, a full report can be made."
    )
    methodology_note: str
    """Why other software can give slightly different results (after the method table)."""
    disclaimer: str

    def model_post_init(self, _context: object) -> None:
        unknown = [
            d
            for d in (
                *self.key_vargas,
                *(c.division for c in (*self.charts, *self.divisional_charts)),
            )
            if d not in VARGA_DIVISIONS
        ]
        if unknown:
            raise ValueError(f"unsupported divisions {unknown}")


@cache
def kundli_config() -> KundliConfig:
    data = yaml.safe_load((_HERE / "kundli.yaml").read_text(encoding="utf-8"))
    return KundliConfig.model_validate(data)


@cache
def brihat_config() -> KundliConfig:
    """The Brihat (complete) Kundli: every calculation page (``brihat_kundli.yaml``)."""
    data = yaml.safe_load((_HERE / "brihat_kundli.yaml").read_text(encoding="utf-8"))
    return KundliConfig.model_validate(data)


class FocusPart(BaseModel):
    model_config = _STRICT

    title: str
    about: str
    """One line on it, for the contents page."""
    chapters: tuple[str, ...]
    """Chapter keys; "lord-10" is the chapter of the planet ruling the 10th house."""


class FocusConfig(BaseModel):
    """A report on part of life (career, marriage, wealth...): a lighter Kundli, then only the
    chapters and life-area readings that speak to it (``focused_reports.yaml``)."""

    model_config = _STRICT

    id: str
    """The product's ``report``."""
    base: Literal["janma-kundli", "brihat-kundli"]
    """The Kundli pages it starts from."""
    kundli: dict[str, Any] = {}
    """Changes to the base's settings (``KundliConfig`` fields), e.g. fewer charts."""
    parts: tuple[FocusPart, ...] = ()
    """For a report on one part of life: its own parts, each with its chapters in this order
    (instead of ``chapters``). Its passages then keep only what speaks to that part of life."""
    label: str | None = None
    """The labelled paragraph kept from each reading ("Work and money"); the rest is left out."""
    houses: tuple[int, ...] = ()
    """The houses this part of life is read from; aspects on other houses are left out."""
    main_houses: tuple[int, ...] = ()
    """Of these, the ones whose lord is read in full; the first is on the opening page."""
    topics: dict[int, str] = {}
    """What each house stands for here, in place of everything it can mean."""
    intros: dict[str, str] = {}
    """What a chapter is read for here, by key, instead of its general introduction."""
    good_times: tuple[str, ...] = ()
    """The areas whose favourable periods are listed (``good_times.yaml``)."""
    good_times_years: int = 15
    chapters: tuple[str, ...] | None = None
    """The chapter keys kept (``Chapter.key``), in the report's usual order; None for all."""
    domains: tuple[Domain, ...] | None = None
    """The life-area readings kept (the rest of the findings); None for all."""
    introduction: str
    transits: tuple[Graha, ...] = ()
    """Slow planets whose transit is read stay by stay (Jupiter, Saturn; Rahu brings Ketu)."""
    transit_years: float = 2.0
    """From the report's date, for this long..."""
    transit_until: dt.date | None = None
    """...or until this date."""
    remedies: bool = False
    """Classical remedies for the planets the chart shows need support (``remedies.yaml``)."""

    def kundli_config(self) -> KundliConfig:
        base = kundli_config() if self.base == "janma-kundli" else brihat_config()
        return KundliConfig.model_validate({**base.model_dump(), **self.kundli, "id": self.id})


@cache
def focused_configs() -> dict[str, FocusConfig]:
    data = yaml.safe_load((_HERE / "focused_reports.yaml").read_text(encoding="utf-8"))
    configs = [FocusConfig.model_validate(item) for item in data["reports"]]
    return {c.id: c for c in configs}
