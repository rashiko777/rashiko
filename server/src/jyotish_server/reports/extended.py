"""The extra calculation pages of the Brihat (complete) Kundali: birth summary (avakhada chakra),
planetary friendships, Ashtakavarga charts, Vimshottari to the third level and Yogini dasha.
Switched on per report in its YAML; the Detailed Horoscope keeps its shorter form."""

import calendar
import datetime as dt
from collections.abc import Callable, Sequence

from jyotish_engine.ashtakoota import MoonFacts, moon_qualities
from jyotish_engine.dignity import (
    Relationship,
    compound_relationship,
    natural_relationship,
    sign_lord,
    temporal_relationship,
)
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import ChartFacts
from jyotish_engine.jaimini import KARAKA_ABBREVIATIONS, Karaka
from jyotish_engine.vimshottari import DashaPeriod
from jyotish_engine.yogini import YoginiPeriod
from jyotish_server.charts import ChartData, ChartStyle
from jyotish_server.charts.layout import ABBREVIATIONS
from jyotish_server.reports import format as fmt
from jyotish_server.reports.tables import ChartView, Row, Table

PLANETS = (Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY, Graha.JUPITER, Graha.VENUS,
           Graha.SATURN)  # fmt: skip
ELEMENTS = ("Fire", "Earth", "Air", "Water")
"""Aries fire, Taurus earth, Gemini air, Cancer water, and so on round the zodiac."""


def _add_months(day: dt.date, months: int) -> dt.date:
    year, month = divmod(day.month - 1 + months, 12)
    year, month = day.year + year, month + 1
    return dt.date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def _ymd(start: dt.date, end: dt.date) -> str:
    """Years, months and days from ``start`` to ``end``: whole calendar months first (a month
    from 31 Jan is 29 Feb in a leap year), then the days left."""
    months = (end.year - start.year) * 12 + end.month - start.month
    if _add_months(start, months) > end:
        months -= 1
    days = (end - _add_months(start, months)).days
    return f"{months // 12} y {months % 12} m {days} d"


def avakhada(facts: ChartFacts, zone: dt.tzinfo) -> tuple[tuple[str, str], ...]:
    """The traditional birth summary (avakhada chakra)."""
    moon_row = facts.planet_table.planets[Graha.MOON]
    moon = MoonFacts.from_longitude(moon_row.longitude)
    q = moon_qualities(moon)
    lagna = facts.planet_table.lagna.rashi
    birth_day = facts.birth.utc.astimezone(zone).date()
    first_maha = facts.vimshottari.mahadashas[0]
    rows = [
        ("Lagna", f"{lagna.english}, ruled by {sign_lord(lagna).value}"),
        ("Moon sign (rashi)", f"{moon.sign.english}, ruled by {sign_lord(moon.sign).value}"),
        (
            "Nakshatra",
            f"{moon.nakshatra.english}, pada {moon.pada}, ruled by {moon.nakshatra.lord.value}",
        ),
        ("Sun sign", facts.planet_table.planets[Graha.SUN].rashi.english),
        ("Varna", q.varna),
        ("Vashya", q.vashya),
        ("Yoni", q.yoni),
        ("Gana", q.gana),
        ("Nadi", q.nadi),
        ("Tattva (element)", ELEMENTS[int(moon.sign) % 4]),
        (
            "Vimshottari balance at birth",
            f"{first_maha.lord.value}, {_ymd(birth_day, first_maha.end.astimezone(zone).date())}",
        ),
    ]
    if facts.yogini is not None:
        first = facts.yogini.mahadashas[0]
        rows.append(("Yogini balance at birth", f"{first.name} ({first.lord.value}), "
                     f"{_ymd(birth_day, first.end.astimezone(zone).date())}"))  # fmt: skip
    return tuple(rows)


def _relation_table(title: str, cell: Callable[[Graha, Graha], Relationship]) -> Table:
    return Table(
        title=title,
        header=("", *(ABBREVIATIONS[p] for p in PLANETS)),
        rows=tuple(
            Row(
                cells=(
                    p.value,
                    *("—" if p is q else cell(p, q).value.capitalize() for q in PLANETS),
                )
            )
            for p in PLANETS
        ),
    )


def friendships(facts: ChartFacts) -> tuple[Table, ...]:
    """Natural, temporary and compound (five-fold) relationships of the seven planets."""
    signs = {p: facts.planet_table.planets[p].rashi for p in PLANETS}
    return (
        _relation_table(
            "Natural relationships (how the row planet regards the column planet)",
            natural_relationship,
        ),
        _relation_table(
            "Temporary relationships (from the planets' places in this chart)",
            lambda p, q: temporal_relationship(signs[p], signs[q]),
        ),
        _relation_table(
            "Compound relationships (natural and temporary combined)",
            lambda p, q: compound_relationship(p, q, signs),
        ),
    )


def ashtakavarga_charts(
    facts: ChartFacts, draw: Sequence[Callable[[ChartData, ChartStyle], str]], style: ChartStyle
) -> tuple[ChartView, ...]:
    """Each planet's benefic points (and the total) drawn sign by sign."""
    av = facts.ashtakavarga
    lagna = facts.planet_table.lagna.rashi
    views = []
    for title, values in (
        *((f"{p.value} ({sum(av.bav[p])})", av.bav[p]) for p in PLANETS),
        (f"Sarva ({sum(av.sav)})", av.sav),
    ):
        data = ChartData(
            title=title,
            first_house=lagna,
            cells={sign: (str(values[int(sign)]),) for sign in Rashi},
        )
        views.append(ChartView(title=title, svgs=tuple(d(data, style) for d in draw)))
    return tuple(views)


def _row(path: str, start: dt.datetime, end: dt.datetime, zone: dt.tzinfo, now: bool) -> Row:
    return Row(
        cells=(
            path,
            fmt.date(start.astimezone(zone).date()),
            fmt.date(end.astimezone(zone).date()),
        ),
        highlight=now,
    )


def all_antardashas(facts: ChartFacts, zone: dt.tzinfo) -> tuple[Table, ...]:
    vim = facts.vimshottari
    running = {p.path for p in vim.current}
    return tuple(
        Table(
            title=f"Antardashas in {maha.lord.value} mahadasha",
            header=("Dasha", "From", "To"),
            rows=tuple(
                _row("-".join(g.value for g in a.path), a.start, a.end, zone, a.path in running)
                for a in vim.antardashas
                if a.path[0] is maha.lord
            ),
        )
        for maha in vim.mahadashas
    )


def pratyantardashas(facts: ChartFacts, zone: dt.tzinfo, mahadashas: int) -> tuple[Table, ...]:
    """Third-level periods for the running main period and the ``mahadashas - 1`` after it."""
    vim = facts.vimshottari
    running = {p.path for p in vim.current}
    first = next((i for i, m in enumerate(vim.mahadashas) if m.path in running), 0)
    tables = []
    for maha in vim.mahadashas[first : first + mahadashas]:
        for antar in (a for a in vim.antardashas if a.path[0] is maha.lord):
            subs: list[DashaPeriod] = [p for p in vim.pratyantardashas if p.path[:2] == antar.path]
            tables.append(
                Table(
                    title=f"Pratyantar dashas in {antar.path[0].value}-{antar.path[1].value}",
                    header=("Dasha", "From", "To"),
                    rows=tuple(
                        _row(
                            "-".join(g.value for g in p.path),
                            p.start,
                            p.end,
                            zone,
                            p.path in running,
                        )
                        for p in subs
                    ),
                )
            )
    return tuple(tables)


def yogini_tables(facts: ChartFacts, zone: dt.tzinfo, antar_tables: int) -> tuple[Table, ...]:
    """Yogini main periods for 120 years, and the sub-periods of the running one and the next."""
    if facts.yogini is None:
        return ()
    yogini = facts.yogini
    now = facts.as_of

    def running(p: YoginiPeriod) -> bool:
        return now is not None and p.start <= now < p.end

    def label(p: YoginiPeriod) -> str:
        return "-".join(p.path) + f" ({p.lord.value})"

    main = Table(
        title="Yogini dasha (main periods)",
        header=("Dasha", "From", "To"),
        rows=tuple(_row(label(m), m.start, m.end, zone, running(m)) for m in yogini.mahadashas),
    )
    first = next((i for i, m in enumerate(yogini.mahadashas) if running(m)), 0)
    subs = []
    for maha in yogini.mahadashas[first : first + antar_tables]:
        periods = [
            a
            for a in yogini.antardashas
            if a.path[0] == maha.name and maha.start_jd <= a.start_jd < maha.end_jd
        ]
        subs.append(Table(
            title=f"Sub-periods in {maha.name} ({maha.lord.value})",
            header=("Dasha", "From", "To"),
            rows=tuple(_row(label(a), a.start, a.end, zone, running(a)) for a in periods),
        ))  # fmt: skip
    return (main, *subs)


ARUDHA_NAMES = {1: "A1 (Arudha Lagna)", 12: "A12 (Upapada)"}


def jaimini_tables(facts: ChartFacts) -> tuple[Table, ...]:
    """Chara karakas, and the Arudha padas with the Karakamsha."""
    j = facts.jaimini
    if j is None:
        return ()
    karakas = Table(
        title="Chara karakas (eight, Rahu counted backwards)",
        header=("Karaka", "Planet", "Degrees counted"),
        rows=tuple(
            Row(
                cells=(
                    f"{r.karaka.value} ({KARAKA_ABBREVIATIONS[r.karaka]})",
                    r.graha.value,
                    fmt.dms(r.degrees),
                ),
                highlight=r.karaka is Karaka.ATMA,
            )
            for r in j.karakas
        ),
    )
    padas = Table(
        title="Arudha padas",
        header=("Pada", "Of house", "Sign"),
        rows=(
            *(
                Row(
                    cells=(ARUDHA_NAMES.get(h, f"A{h}"), str(h), j.arudhas[h].english),
                    highlight=h in ARUDHA_NAMES,
                )
                for h in range(1, 13)
            ),
            Row(cells=("Karakamsha", "Atmakaraka's Navamsa", j.karakamsha.english), highlight=True),
        ),
    )
    return (karakas, padas)
