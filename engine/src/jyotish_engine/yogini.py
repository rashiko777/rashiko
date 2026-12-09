"""Yogini dasha: a 36-year cycle of eight Yoginis, from the natal Moon (tables in yogini.yaml).

Periods use the same year length as Vimshottari (the profile's dasha year), so both dashas
follow the same convention as Jagannatha Hora.
"""

import datetime as dt
from functools import cache

import yaml
from pydantic import BaseModel, ConfigDict, Field

from jyotish_engine.chrono import utc_from_julian_day
from jyotish_engine.classical import DATA_DIR, Citation
from jyotish_engine.domain import Graha
from jyotish_engine.nakshatra import nakshatra_position
from jyotish_engine.vimshottari import DashaTimescale

_STRICT = ConfigDict(extra="forbid", frozen=True)


class Yogini(BaseModel):
    model_config = _STRICT

    name: str
    lord: Graha
    years: int = Field(ge=1)


class YoginiTable(BaseModel):
    model_config = _STRICT

    source: Citation
    yoginis: tuple[Yogini, ...] = Field(min_length=8, max_length=8)

    @property
    def total_years(self) -> int:
        return sum(y.years for y in self.yoginis)


@cache
def yogini_table() -> YoginiTable:
    data = yaml.safe_load((DATA_DIR / "yogini.yaml").read_text(encoding="utf-8"))
    return YoginiTable.model_validate(data)


class YoginiPeriod(BaseModel):
    model_config = _STRICT

    path: tuple[str, ...]
    """Yogini names from the main period down, e.g. ("Ulka", "Siddha")."""
    lord: Graha
    start_years: float
    end_years: float
    """Dasha years from birth (negative = before birth)."""
    start_jd: float
    end_jd: float

    @property
    def name(self) -> str:
        return self.path[-1]

    @property
    def start(self) -> dt.datetime:
        return utc_from_julian_day(self.start_jd)

    @property
    def end(self) -> dt.datetime:
        return utc_from_julian_day(self.end_jd)


class YoginiDasha(BaseModel):
    model_config = _STRICT

    birth_yogini: str
    balance_years: float
    mahadashas: tuple[YoginiPeriod, ...]
    antardashas: tuple[YoginiPeriod, ...]


def birth_yogini_index(nakshatra_number: int) -> int:
    """0-based index into the Yogini order for a nakshatra numbered 1 (Ashwini) to 27."""
    remainder = (nakshatra_number + 3) % 8
    return (remainder - 1) % 8  # remainder 1 = Mangala (0) ... remainder 0 = Sankata (7)


def build_yogini(
    moon_longitude: float, timescale: DashaTimescale, *, span_years: float = 120
) -> YoginiDasha:
    """Main periods from the one running at birth until ``span_years`` after birth."""
    table = yogini_table()
    order = table.yoginis
    position = nakshatra_position(moon_longitude)
    first = birth_yogini_index(int(position.nakshatra) + 1)
    balance = order[first].years * position.fraction_left

    def period(path: tuple[str, ...], lord: Graha, start: float, end: float) -> YoginiPeriod:
        return YoginiPeriod(path=path, lord=lord, start_years=start, end_years=end,
                            start_jd=timescale.jd(start), end_jd=timescale.jd(end))  # fmt: skip

    mahas: list[YoginiPeriod] = []
    start, index = balance - order[first].years, first
    while start < span_years:
        y = order[index % 8]
        mahas.append(period((y.name,), y.lord, start, start + y.years))
        start += y.years
        index += 1
    antars: list[YoginiPeriod] = []
    for maha in mahas:
        own = next(i for i, y in enumerate(order) if y.name == maha.name)
        length = maha.end_years - maha.start_years
        sub_start = maha.start_years
        for step in range(8):
            y = order[(own + step) % 8]
            end = maha.end_years if step == 7 else sub_start + length * y.years / table.total_years
            antars.append(period((maha.name, y.name), y.lord, sub_start, end))
            sub_start = end
    return YoginiDasha(birth_yogini=order[first].name, balance_years=balance,
                       mahadashas=tuple(mahas), antardashas=tuple(antars))  # fmt: skip
