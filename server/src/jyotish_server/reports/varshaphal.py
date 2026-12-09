"""Varshaphal pages: one section per annual chart (texts in ``varshaphal.yaml``)."""

import datetime as dt
from collections.abc import Callable
from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import utc_from_julian_day
from jyotish_engine.dignity import sign_lord
from jyotish_engine.domain import Graha, Rashi, deg_in_sign
from jyotish_engine.facts import ChartFacts
from jyotish_engine.varshaphal import AnnualChart
from jyotish_server.charts import ChartData, ChartStyle
from jyotish_server.charts.layout import ABBREVIATIONS, RETROGRADE_MARK
from jyotish_server.reports import format as fmt
from jyotish_server.reports.chart_readings import chart_readings
from jyotish_server.reports.tables import ChartView, Row, Table

_FROZEN = ConfigDict(frozen=True, extra="forbid")
Drawers = tuple[Callable[[ChartData, ChartStyle], str], ...]


class VarshaphalTexts(BaseModel):
    model_config = _FROZEN

    intro: str
    officials: str
    muntha: dict[int, str]
    lagna: dict[str, str]
    mudda: dict[Graha, str]
    planet_year: dict[Graha, str]
    house_year: dict[int, str]


@cache
def varshaphal_texts() -> VarshaphalTexts:
    path = Path(__file__).parent / "varshaphal.yaml"
    texts = VarshaphalTexts.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    houses = set(range(1, 13))
    if set(texts.muntha) != houses or set(texts.house_year) != houses:
        raise ValueError("varshaphal.yaml needs every house")
    if set(texts.mudda) != set(Graha) or set(texts.planet_year) != set(Graha):
        raise ValueError("varshaphal.yaml needs every planet")
    if set(texts.lagna) != {r.english for r in Rashi}:
        raise ValueError("varshaphal.yaml needs every sign")
    return texts


class YearReading(BaseModel):
    model_config = _FROZEN

    heading: str
    text: str


class AnnualPage(BaseModel):
    model_config = _FROZEN

    title: str
    dates: str
    chart: ChartView
    facts: tuple[tuple[str, str], ...]
    readings: tuple[YearReading, ...]
    planets: tuple[YearReading, ...]
    houses: tuple[YearReading, ...] = ()
    """Each house of the annual chart, read through where its lord sits."""
    mudda: Table
    mudda_readings: tuple[YearReading, ...]


class Varshaphal(BaseModel):
    model_config = _FROZEN

    intro: str
    officials_note: str
    years: tuple[AnnualPage, ...]


def _the(g: Graha) -> str:
    return f"The {g.value}" if g in (Graha.SUN, Graha.MOON) else g.value


def _name(g: Graha) -> str:
    """The planet's name inside a sentence ("the Sun", "Mars")."""
    return f"the {g.value}" if g in (Graha.SUN, Graha.MOON) else g.value


def _ordinal(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def _when(jd: float, zone: dt.tzinfo) -> dt.datetime:
    return utc_from_julian_day(jd).astimezone(zone)


def annual_chart_data(year: AnnualChart, start_year: int) -> ChartData:
    cells: dict[Rashi, list[str]] = {sign: [] for sign in Rashi}
    cells[year.lagna_sign].append(f"{ABBREVIATIONS['Lagna']} {int(deg_in_sign(year.lagna))}°")
    for g in Graha:
        label = ABBREVIATIONS[g.value]
        if year.retrograde[g] and g not in (Graha.RAHU, Graha.KETU):
            label += RETROGRADE_MARK
        cells[year.sign(g)].append(f"{label} {int(deg_in_sign(year.longitudes[g]))}°")
    cells[year.muntha].append("Mu")
    return ChartData(
        title=f"Year {start_year}",
        first_house=year.lagna_sign,
        cells={sign: tuple(labels) for sign, labels in cells.items()},
    )


def _link(n: int, m: int) -> str:
    if m == n:
        return "in its own house, so these matters are well protected this year"
    if m in (1, 4, 5, 7, 9, 10):
        return "a favourable link"
    if m in (6, 8, 12):
        return "a link that asks for some care"
    return "a link that brings effort and gains"


def _lord_note(what: str, lord: Graha, year: AnnualChart) -> str:
    house = year.house(lord)
    quality = (
        "which Tajika counts as supportive" if house in (1, 2, 3, 4, 5, 7, 9, 10, 11)
        else "which Tajika counts as weakening, so its good results need more effort"
    )  # fmt: skip
    name = _name(lord)
    return f"The {what}'s lord, {name}, is in the {_ordinal(house)} house of the year, {quality}."


def house_readings(year: AnnualChart) -> tuple[YearReading, ...]:
    topics = chart_readings().house_topics
    readings = []
    for n in range(1, 13):
        sign = Rashi((int(year.lagna_sign) + n - 1) % 12)
        lord = sign_lord(sign)
        m = year.house(lord)
        text = (
            f"The year's {_ordinal(n)} house ({sign.english}), for {topics[n]}, is ruled by "
            f"{_name(lord)}, which "
            f"sits in its {_ordinal(m)} house"
        )
        if m == n:
            text += f": {_link(n, m)}."
        else:
            text += f". This year {topics[n]} are tied to {topics[m]}: {_link(n, m)}."
        readings.append(YearReading(heading=f"The {_ordinal(n)} house of the year", text=text))
    return tuple(readings)


def annual_page(
    year: AnnualChart, zone: dt.tzinfo, drawers: Drawers, style: ChartStyle
) -> AnnualPage:
    texts = varshaphal_texts()
    start, end = _when(year.start_jd, zone), _when(year.end_jd, zone)
    data = annual_chart_data(year, start.year)
    facts = [
        ("Year begins (Varsha pravesh)", f"{fmt.date(start.date())}, {start:%H:%M:%S}"),
        ("Year ends", fmt.date(end.date())),
        ("Lagna of the year", f"{year.lagna_sign.english} {fmt.dms(deg_in_sign(year.lagna))}"),
        ("Muntha", f"{year.muntha.english}, in the {_ordinal(year.muntha_house)} house"),
        ("Day or night year", "Day" if year.day_birth else "Night"),
        *((k, v.value) for k, v in year.officials.items()),
    ]
    planets = tuple(
        YearReading(
            heading=f"{g.value} in the {_ordinal(year.house(g))} house ({year.sign(g).english})",
            text=f"{_the(g)} {texts.planet_year[g]} {texts.house_year[year.house(g)]}.",
        )
        for g in Graha
    )
    mudda = Table(
        title="Mudda dasha (the year's periods)",
        header=("Period", "From", "To"),
        rows=tuple(
            Row(
                cells=(
                    p.lord.value,
                    fmt.date(_when(p.start_jd, zone).date()),
                    fmt.date(_when(p.end_jd, zone).date()),
                )
            )
            for p in year.mudda
        ),
    )
    return AnnualPage(
        title=f"Your year {start.year}-{end.year % 100:02d} (from your birthday at age {year.age})",
        dates=f"{fmt.date(start.date())} to {fmt.date(end.date())}",
        chart=ChartView(title="Annual chart", svgs=tuple(d(data, style) for d in drawers)),
        facts=tuple(facts),
        readings=(
            YearReading(
                heading=f"The year's Lagna: {year.lagna_sign.english}",
                text=texts.lagna[year.lagna_sign.english],
            ),
            YearReading(
                heading=f"Muntha in the {_ordinal(year.muntha_house)} house",
                text=" ".join(texts.muntha[year.muntha_house].split())
                + " "
                + _lord_note("Muntha", sign_lord(year.muntha), year),
            ),
        ),
        planets=planets,
        houses=house_readings(year),
        mudda=mudda,
        mudda_readings=tuple(
            YearReading(
                heading=f"{p.lord.value} period, {fmt.date(_when(p.start_jd, zone).date())}",
                text=f"{texts.mudda[p.lord]} In this year's chart {_name(p.lord)} is in the "
                f"{_ordinal(year.house(p.lord))} house, so the period turns its themes "
                f"{texts.house_year[year.house(p.lord)]}.",
            )
            for p in year.mudda
        ),
    )


def build_varshaphal(
    facts: ChartFacts, zone: dt.tzinfo, drawers: Drawers, style: ChartStyle, years: int
) -> Varshaphal | None:
    if not facts.varshaphal:  # not computed (build_chart_facts(varshaphal_years=...))
        return None
    if len(facts.varshaphal) < years:
        raise ValueError(f"the facts carry {len(facts.varshaphal)} annual charts, not {years}")
    texts = varshaphal_texts()
    return Varshaphal(
        intro=" ".join(texts.intro.split()),
        officials_note=" ".join(texts.officials.split()),
        years=tuple(annual_page(y, zone, drawers, style) for y in facts.varshaphal[:years]),
    )
