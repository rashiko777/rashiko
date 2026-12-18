"""Everything the Kundli template shows, already formatted. The template only lays it out.

Keeping formatting here (not in the template) makes every value testable without rendering a PDF.
"""

import datetime as dt
from collections.abc import Callable, Mapping
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import load_zone
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import LAGNA, ChartFacts
from jyotish_engine.nakshatra import nakshatra_position
from jyotish_engine.vimshottari import DashaPeriod
from jyotish_interpret.chart import ChartView as InterpretView
from jyotish_server.charts import (
    ChartData,
    ChartStyle,
    chart_data,
    north_indian_svg,
    south_indian_svg,
)
from jyotish_server.charts.layout import ABBREVIATIONS
from jyotish_server.reports import extended
from jyotish_server.reports import format as fmt
from jyotish_server.reports.ashtakavarga_readings import (
    AshtakavargaReadings,
    ashtakavarga_readings,
)
from jyotish_server.reports.config import ChartSpec, KundliConfig
from jyotish_server.reports.dasha_readings import (
    PeriodReading,
    PratyantarGroup,
    dasha_readings,
    pratyantar_readings,
)
from jyotish_server.reports.jaimini_readings import JaiminiReadings, jaimini_readings
from jyotish_server.reports.manglik import ManglikCheck, manglik_check
from jyotish_server.reports.methodology import methodology, varga_convention
from jyotish_server.reports.months import Months, build_months
from jyotish_server.reports.shadbala_report import ShadbalaPages, shadbala_pages
from jyotish_server.reports.tables import ChartView, Row, Table
from jyotish_server.reports.timeline import Timeline, build_timeline
from jyotish_server.reports.timing import (
    SaturnPeriods,
    SlowPlanets,
    YearAhead,
    saturn_periods,
    slow_planets,
    year_ahead,
)
from jyotish_server.reports.varshaphal import Varshaphal, build_varshaphal
from jyotish_server.reports.yogini_readings import YoginiReadings, yogini_readings

_FROZEN = ConfigDict(frozen=True, extra="forbid")
_CHART_STYLE = ChartStyle(size=300, stroke_width=1.5, lagna_fill="#ffe3ae")


class ChartStyleChoice(StrEnum):
    NORTH = "north"
    SOUTH = "south"
    BOTH = "both"


class ReportSubject(BaseModel):
    """Personal details shown in the report; kept out of the engine on purpose."""

    model_config = _FROZEN

    name: str
    place: str
    time_unsure: bool = False
    time_unknown: bool = False
    """No birth time: the chart is made for 12:00 noon and everything that needs the time (the
    Lagna, houses, divisional charts, dashas) is left out."""


class KundliContext(BaseModel):
    model_config = _FROZEN

    title: str
    name: str
    time_unsure_note: str | None
    glance: tuple[tuple[str, str, str], ...] = ()
    """The chart at a glance, for the report's opening page: (label, value, what it means)."""
    birth: tuple[tuple[str, str], ...]
    panchanga: tuple[tuple[str, str], ...]
    charts: tuple[ChartView, ...]
    divisional_charts: tuple[ChartView, ...]
    planets: Table
    bhavas: Table | None
    vargas: Table | None
    current_dasha: str | None
    mahadashas: Table | None
    antardashas: tuple[Table, ...]
    ashtakavarga: Table | None
    avakhada: tuple[tuple[str, str], ...] = ()
    friendships: tuple[Table, ...] = ()
    ashtakavarga_charts: tuple[ChartView, ...] = ()
    pratyantardashas: tuple[Table, ...] = ()
    yogini: tuple[Table, ...] = ()
    dasha_readings: tuple[PeriodReading, ...] = ()
    pratyantar_readings: tuple[PratyantarGroup, ...] = ()
    ashtakavarga_readings: AshtakavargaReadings | None = None
    shadbala: ShadbalaPages | None = None
    jaimini_readings: JaiminiReadings | None = None
    manglik: ManglikCheck | None = None
    jaimini: tuple[Table, ...] = ()
    saturn: SaturnPeriods | None = None
    year_ahead: YearAhead | None = None
    slow_planets: SlowPlanets | None = None
    timeline: Timeline | None = None
    varshaphal: Varshaphal | None = None
    months: Months | None = None
    yogini_readings: YoginiReadings | None = None
    methodology: tuple[tuple[str, str], ...]
    methodology_note: str
    precise_positions: tuple[tuple[str, str], ...] = ()
    """Technical detail (ADR-0015): each point's position to 1/100 of an arcsecond and its full
    sidereal longitude, as used in every calculation."""
    disclaimer: str
    footer: str
    dasha_bars: tuple[tuple[str, str, int, bool], ...] = ()
    """The main periods for a drawing: lord, years, length (% of the longest), running now."""


def _display_zone(facts: ChartFacts) -> dt.tzinfo:
    if facts.input.timezone is not None:
        return load_zone(facts.input.timezone)
    return dt.timezone(facts.birth.utc_offset)


def _sign_deg(longitude: float) -> str:
    sign = Rashi.of(longitude)
    return f"{fmt.SIGN_ABBREVIATIONS[sign]} {fmt.dms(longitude - 30 * sign)}"


def _birth(facts: ChartFacts, subject: ReportSubject) -> tuple[tuple[str, str], ...]:
    b, i = facts.birth, facts.input
    zone = (
        f"{i.timezone} ({fmt.utc_offset(b.utc_offset)})"
        if i.timezone
        else fmt.utc_offset(b.utc_offset)
    )
    lagna = facts.planet_table.lagna
    ayanamsa = facts.profile.ayanamsa.value.replace("_", " ").title()
    return (
        ("Name", subject.name),
        ("Date of birth", fmt.date(b.local_date)),
        ("Time of birth", b.local_time.strftime("%H:%M:%S")),
        ("Place", subject.place),
        (
            "Coordinates",
            f"{fmt.coordinate(i.latitude, 'N', 'S')}, {fmt.coordinate(i.longitude, 'E', 'W')}",
        ),
        ("Time zone", zone),
        ("Universal time", b.utc.strftime("%Y-%m-%d %H:%M:%S UTC")),
        ("Ayanamsa", f"{ayanamsa} {fmt.dms(facts.ayanamsa)}"),
        ("Lagna", f"{lagna.rashi.english} {fmt.dms(lagna.deg_in_sign)}"),
    )


def _panchanga(facts: ChartFacts) -> tuple[tuple[str, str], ...]:
    p = facts.panchanga
    moon = facts.planet_table.planets[Graha.MOON]
    return (
        ("Vara (weekday)", p.vara.english),
        ("Tithi", f"{p.tithi.display} ({fmt.percent(p.tithi.fraction_left)} left)"),
        (
            "Nakshatra",
            f"{p.nakshatra.english} pada {moon.pada} "
            f"({fmt.percent(p.nakshatra_fraction_left)} left)",
        ),
        ("Yoga", f"{p.yoga.yoga.english} ({fmt.percent(p.yoga.fraction_left)} left)"),
        ("Karana", str(p.karana.value)),
        ("Sunrise", p.sunrise_local.strftime("%H:%M:%S")),
        ("Sunset", p.sunset_local.strftime("%H:%M:%S")),
    )


def drawers(style: ChartStyleChoice) -> tuple[Callable[[ChartData, ChartStyle], str], ...]:
    return {
        ChartStyleChoice.NORTH: (north_indian_svg,),
        ChartStyleChoice.SOUTH: (south_indian_svg,),
        ChartStyleChoice.BOTH: (north_indian_svg, south_indian_svg),
    }[style]


def draw_charts(
    facts: ChartFacts,
    specs: tuple[ChartSpec, ...],
    style: ChartStyleChoice,
    *,
    show_lagna: bool = True,
    details: bool = False,
) -> tuple[ChartView, ...]:
    """With ``details`` (divisional charts), each chart also gets its table of placements and its
    calculation convention."""
    views = []
    for spec in specs:
        data = chart_data(
            facts,
            spec.division,
            reference=spec.reference,
            title=spec.label or spec.title,
            degrees=spec.degrees,
            show_lagna=show_lagna,
        )
        svgs = tuple(d(data, _CHART_STYLE) for d in drawers(style))
        if details:
            method = facts.profile.varga_method(spec.division)
            views.append(
                ChartView(
                    title=spec.title,
                    svgs=svgs,
                    table=varga_table(facts, spec.division),
                    convention=varga_convention(spec.division, method),
                    note=spec.note,
                )
            )
        else:
            views.append(ChartView(title=spec.title, svgs=svgs))
    return tuple(views)


def varga_table(facts: ChartFacts, division: int) -> Table:
    """The Lagna and the nine grahas in D``division``: sign, sign number (Aries 1) and house
    counted from this chart's own Lagna."""
    signs = facts.vargas[division]
    lagna = signs[LAGNA]
    return Table(
        title=f"D{division} placements",
        header=("", "Sign", "No.", "House"),
        rows=tuple(
            Row(
                cells=(
                    body,
                    signs[body].english,
                    str(int(signs[body]) + 1),
                    str((int(signs[body]) - int(lagna)) % 12 + 1),
                )
            )
            for body in (LAGNA, *(g.value for g in Graha))
        ),
    )


def _planets(facts: ChartFacts) -> Table:
    rows = []
    for graha, row in facts.planet_table.planets.items():
        notes = [
            label
            for label, flag in (
                ("Retrograde", row.retrograde and graha not in (Graha.RAHU, Graha.KETU)),
                ("Combust", facts.combust[graha]),
                ("Vargottama", facts.vargottama[graha.value]),
            )
            if flag
        ]
        dignity = facts.dignity.get(graha)
        rows.append(
            Row(
                cells=(
                    graha.value,
                    row.rashi.english,
                    fmt.dms(row.deg_in_sign),
                    f"{row.nakshatra.english} {row.pada}",
                    row.nakshatra_lord.value,
                    str(row.house),
                    str(facts.bhava_of[graha]),
                    dignity.value.capitalize() if dignity else "—",
                    ", ".join(notes),
                )
            )
        )
    lagna = facts.planet_table.lagna
    rows.insert(
        0,
        Row(
            cells=(
                LAGNA,
                lagna.rashi.english,
                fmt.dms(lagna.deg_in_sign),
                f"{lagna.nakshatra.english} {lagna.pada}",
                lagna.nakshatra_lord.value,
                "1",
                "1",
                "—",
                "Vargottama" if facts.vargottama[LAGNA] else "",
            )
        ),
    )
    header = (
        "Body",
        "Sign",
        "Degree",
        "Nakshatra pada",
        "Nakshatra lord",
        "House",
        "Bhava",
        "Dignity",
        "Notes",
    )
    return Table(title="Planets", header=header, rows=tuple(rows))


def _bhavas(facts: ChartFacts) -> Table:
    occupants: dict[int, list[str]] = {n: [] for n in range(1, 13)}
    for graha, house in facts.bhava_of.items():
        occupants[house].append(ABBREVIATIONS[graha])
    rows = tuple(
        Row(
            cells=(
                str(b.number),
                _sign_deg(b.start),
                _sign_deg(b.middle),
                _sign_deg(b.end),
                " ".join(occupants[b.number]),
            )
        )
        for b in facts.bhavas.houses
    )
    system = facts.bhavas.system.value.capitalize()
    return Table(
        title=f"Bhavas (houses, {system} system)",
        header=("House", "Start", "Middle", "End", "Planets"),
        rows=rows,
    )


def _vargas(facts: ChartFacts, config: KundliConfig) -> Table:
    bodies = (LAGNA, *(g.value for g in Graha))
    rows = tuple(
        Row(
            cells=(
                body,
                *(fmt.SIGN_ABBREVIATIONS[facts.vargas[d][body]] for d in config.key_vargas),
            )
        )
        for body in bodies
    )
    return Table(
        title="Divisional charts (sign of each body)",
        header=("Body", *(f"D{d}" for d in config.key_vargas)),
        rows=rows,
    )


def _dasha_row(period: DashaPeriod, zone: dt.tzinfo, current: set[tuple[Graha, ...]]) -> Row:
    return Row(
        cells=(
            "-".join(g.value for g in period.path),
            fmt.date(period.start.astimezone(zone).date()),
            fmt.date(period.end.astimezone(zone).date()),
        ),
        highlight=period.path in current,
    )


def _dashas(facts: ChartFacts, config: KundliConfig) -> tuple[str | None, Table, tuple[Table, ...]]:
    vim, zone = facts.vimshottari, _display_zone(facts)
    current_paths = {p.path for p in vim.current}
    current = " / ".join(p.lord.value for p in vim.current) or None
    maha = Table(
        title="Vimshottari mahadashas",
        header=("Dasha", "From", "To"),
        rows=tuple(_dasha_row(p, zone, current_paths) for p in vim.mahadashas),
    )
    start = next((i for i, m in enumerate(vim.mahadashas) if m.path in current_paths), 0)
    tables = []
    for maha_period in vim.mahadashas[start : start + config.antardasha_tables]:
        subs = [a for a in vim.antardashas if a.path[0] is maha_period.lord]
        tables.append(
            Table(
                title=f"Antardashas in {maha_period.lord.value} mahadasha",
                header=("Dasha", "From", "To"),
                rows=tuple(_dasha_row(a, zone, current_paths) for a in subs),
            )
        )
    return current, maha, tuple(tables)


def _dasha_bars(facts: ChartFacts) -> tuple[tuple[str, str, int, bool], ...]:
    vim, zone = facts.vimshottari, _display_zone(facts)
    running = {p.path for p in vim.current}
    longest = max(m.end - m.start for m in vim.mahadashas)
    return tuple(
        (
            m.lord.value,
            f"{m.start.astimezone(zone).year} to {m.end.astimezone(zone).year}",
            round(100 * (m.end - m.start) / longest),
            m.path in running,
        )
        for m in vim.mahadashas
    )


def _ashtakavarga(facts: ChartFacts) -> Table:
    av = facts.ashtakavarga
    rows = [
        Row(cells=(graha.value, *map(str, bindus), str(sum(bindus))))
        for graha, bindus in av.bav.items()
    ]
    rows.append(Row(cells=("Total (SAV)", *map(str, av.sav), str(sum(av.sav))), highlight=True))
    header = ("", *(fmt.SIGN_ABBREVIATIONS[s] for s in Rashi), "Total")
    return Table(title="Ashtakavarga (bindus per sign)", header=header, rows=tuple(rows))


def precise_positions(facts: ChartFacts) -> tuple[tuple[str, str], ...]:
    """The Lagna and the nine grahas at full precision (ADR-0015)."""
    points = [(LAGNA, facts.planet_table.lagna)] + [
        (graha.value, row) for graha, row in facts.planet_table.planets.items()
    ]
    return tuple(
        (
            name,
            f"{row.rashi.english} {fmt.dms(row.deg_in_sign, hundredths=True)} "
            f"(longitude {row.longitude:.6f}°)",
        )
        for name, row in points
    )


def build_kundli_context(
    facts: ChartFacts,
    subject: ReportSubject,
    config: KundliConfig,
    *,
    chart_style: ChartStyleChoice,
    generated_at: dt.datetime,
    period_texts: Mapping[str, str] | None = None,
) -> KundliContext:
    if generated_at.utcoffset() is None:
        raise ValueError("generated_at must be timezone-aware")
    known = not subject.time_unknown
    current, maha, antar = _dashas(facts, config)
    zone = _display_zone(facts)
    if config.all_antardashas:
        antar = extended.all_antardashas(facts, zone)
    # Versions (engine, profile, rules) are recorded with the order, not printed for customers.
    footer = f"Prepared {fmt.date(generated_at.date())}"
    context = KundliContext(
        title=config.title,
        name=subject.name,
        time_unsure_note=config.time_unsure_note if subject.time_unsure else None,
        birth=_birth(facts, subject),
        panchanga=_panchanga(facts),
        charts=draw_charts(facts, config.charts, chart_style),
        divisional_charts=draw_charts(facts, config.divisional_charts, chart_style, details=True),
        planets=_planets(facts),
        bhavas=_bhavas(facts),
        vargas=_vargas(facts, config),
        current_dasha=current,
        mahadashas=maha,
        antardashas=antar,
        ashtakavarga=_ashtakavarga(facts),
        avakhada=extended.avakhada(facts, zone) if config.avakhada else (),
        friendships=extended.friendships(facts) if config.friendships else (),
        ashtakavarga_charts=(
            extended.ashtakavarga_charts(facts, drawers(chart_style), _CHART_STYLE)
            if config.ashtakavarga_charts
            else ()
        ),
        pratyantardashas=extended.pratyantardashas(facts, zone, config.pratyantar_mahadashas),
        yogini=extended.yogini_tables(facts, zone, config.yogini_tables)
        if config.yogini_tables
        else (),
        jaimini_readings=jaimini_readings(facts) if config.jaimini_readings and known else None,
        shadbala=shadbala_pages(facts) if config.shadbala and known else None,
        ashtakavarga_readings=(
            ashtakavarga_readings(facts) if config.ashtakavarga_readings and known else None
        ),
        pratyantar_readings=(
            pratyantar_readings(facts, zone) if config.pratyantar_readings and known else ()
        ),
        dasha_readings=(
            dasha_readings(facts, zone, texts=period_texts) if config.dasha_readings else ()
        ),
        manglik=(
            manglik_check(InterpretView.from_facts(facts), lagna_known=known)
            if config.manglik
            else None
        ),
        jaimini=extended.jaimini_tables(facts) if config.jaimini else (),
        saturn=(
            saturn_periods(facts, zone, generated_at, lagna_known=known)
            if config.sade_sati
            else None
        ),
        year_ahead=(
            year_ahead(facts, zone, generated_at, period_texts, lagna_known=known)
            if config.year_ahead
            else None
        ),
        yogini_readings=(
            yogini_readings(facts, zone, generated_at, lagna_known=known)
            if config.yogini_readings
            else None
        ),
        months=build_months(facts, zone, generated_at, config.months, lagna_known=known),
        varshaphal=(
            build_varshaphal(
                facts, zone, drawers(chart_style), _CHART_STYLE, config.varshaphal_years
            )
            if config.varshaphal_years and known
            else None
        ),
        timeline=build_timeline(
            facts, zone, generated_at, config.timeline_years, period_texts, lagna_known=known
        ),
        slow_planets=slow_planets(
            facts, zone, generated_at, config.transit_years, lagna_known=known
        ),
        methodology=methodology(facts.profile),
        methodology_note=config.methodology_note,
        precise_positions=precise_positions(facts),
        disclaimer=config.disclaimer,
        footer=footer,
        dasha_bars=_dasha_bars(facts),
    )
    context = context.model_copy(update={"glance": _glance(facts, context, known=known)})
    return context if known else _without_birth_time(context, facts, config, chart_style)


def _glance(
    facts: ChartFacts, context: KundliContext, *, known: bool
) -> tuple[tuple[str, str, str], ...]:
    """The few facts most people look for first, each with a line on what it means."""
    table = facts.planet_table
    moon, sun = table.planets[Graha.MOON], table.planets[Graha.SUN]

    def named(r: Rashi) -> str:
        return f"{r.sanskrit} ({r.english})"

    rows: list[tuple[str, str, str]] = []
    if known:
        rows.append(
            (
                "Lagna (rising sign)",
                named(table.lagna.rashi),
                "How you meet the world; the first house of your chart.",
            )
        )
    rows += [
        ("Moon sign (rashi)", named(moon.rashi),
         "Your mind and feelings; the sign your rashiphal is read for."),
        ("Birth nakshatra", f"{facts.panchanga.nakshatra.english}, pada {moon.pada}",
         "The Moon's star at birth; it sets your dasha periods."),
        ("Sun sign (Vedic)", named(sun.rashi), "Your sense of self, purpose and vitality."),
    ]  # fmt: skip
    if context.current_dasha:
        rows.append(
            (
                "Running dasha",
                context.current_dasha,
                "The planetary period shaping these years; see Your periods in time.",
            )
        )
    if context.manglik:
        answer, _, why = context.manglik.verdict.partition(":")
        rows.append(("Manglik", answer.strip(), why.strip() or "The Mangal dosha check."))
    if context.saturn:
        rows.append(
            ("Sade Sati", context.saturn.status, "Saturn's seven and a half years over your Moon.")
        )
    return tuple(rows)


_NOT_WITHOUT_TIME = ("Lagna", "Vimshottari balance at birth", "Yogini balance at birth")


def _without_birth_time(
    context: KundliContext, facts: ChartFacts, config: KundliConfig, style: ChartStyleChoice
) -> KundliContext:
    """The report for a birth whose time is not known: what does not need the time."""
    birth = tuple(
        (k, "Not known: calculated for 12:00 noon" if k == "Time of birth" else v)
        for k, v in context.birth
        if k not in ("Lagna", "Universal time")
    )
    planets = context.planets.model_copy(
        update={
            "header": context.planets.header[:5] + context.planets.header[7:],
            "rows": tuple(
                r.model_copy(update={"cells": r.cells[:5] + r.cells[7:]})
                for r in context.planets.rows
                if r.cells[0] != LAGNA
            ),
        }
    )
    return context.model_copy(
        update={
            "time_unsure_note": " ".join((config.time_unknown_note, moon_day_note(facts))).strip(),
            "birth": birth,
            "charts": draw_charts(
                facts,
                tuple(c for c in config.charts if c.reference != LAGNA),
                style,
                show_lagna=False,
            ),
            "divisional_charts": (),
            "planets": planets,
            "bhavas": None,
            "vargas": None,
            "current_dasha": None,
            "mahadashas": None,
            "dasha_bars": (),
            "antardashas": (),
            "pratyantardashas": (),
            "yogini": (),
            "dasha_readings": (),
            "pratyantar_readings": (),
            "ashtakavarga_readings": None,
            "shadbala": None,
            "jaimini_readings": None,
            "ashtakavarga": None,
            "ashtakavarga_charts": (),
            "jaimini": (),
            "avakhada": tuple((k, v) for k, v in context.avakhada if k not in _NOT_WITHOUT_TIME),
        }
    )


def _sign_name(longitude: float) -> str:
    return Rashi.of(longitude % 360).english


def _nak_name(longitude: float) -> str:
    return nakshatra_position(longitude % 360).nakshatra.english


def moon_day_note(facts: ChartFacts) -> str:
    """If the Moon changed sign or nakshatra during the birth day (12:00 noon is used), say so
    and when, since the Moon-based readings then depend on the time."""
    moon = facts.planet_table.planets[Graha.MOON]
    start = moon.longitude - moon.speed / 2  # local midnight to midnight around noon
    notes = []
    for size, what, name in ((30.0, "sign", _sign_name), (360 / 27, "nakshatra", _nak_name)):
        boundary = (start // size + 1) * size
        if boundary < start + moon.speed:
            hours = (boundary - start) / moon.speed * 24
            at = f"{int(hours):02d}:{int(hours % 1 * 60):02d}"
            notes.append(
                f"The Moon moved from {name(start % 360)} into {name(boundary % 360)} "
                f"{what} at about {at} that day; this report uses its position at noon"
                f" ({name(moon.longitude)})."
            )
    return " ".join(notes)
