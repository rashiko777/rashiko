"""Golden charts: reference values copied by hand from Jagannatha Hora (see docs/verification.md).

A golden chart is a YAML file named ``<id>.yaml``. Files starting with ``_`` (e.g. the template)
are ignored by :func:`load_golden_dir`. Models are strict: unknown keys are errors, so typos in a
hand-written file are caught instead of silently ignored.

Names (signs, planets, nakshatras…) are kept as plain strings here; they are mapped to engine enums
by the comparison tests once those enums exist.
"""

import datetime as dt
import re
from pathlib import Path
from typing import Any, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from jyotish_engine.angles import Axis, parse_coordinate, parse_dms

_STRICT = ConfigDict(extra="forbid", frozen=True)


class GoldenChartError(ValueError):
    """A golden-chart file is unreadable or invalid. The message always names the file."""


# --------------------------------------------------------------------------- YAML loading


class _GoldenYamlLoader(yaml.SafeLoader):
    """SafeLoader that keeps ``23:47:00`` / ``+5:30`` as strings.

    YAML 1.1 (PyYAML) reads colon-separated digits as base-60 numbers: ``23:47:00`` → ``85620``.
    """


_SEXAGESIMAL = re.compile(r"^[-+]?[0-9][0-9_]*(?::[0-9][0-9_]*)+(?:\.[0-9_]*)?$")
_GoldenYamlLoader.yaml_implicit_resolvers = {
    key: list(resolvers) for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
for _first_char in "+-0123456789":
    _GoldenYamlLoader.yaml_implicit_resolvers.setdefault(_first_char, []).insert(
        0, ("tag:yaml.org,2002:str", _SEXAGESIMAL)
    )


# --------------------------------------------------------------------------- models

_UTC_OFFSET = re.compile(r"^(?P<sign>[-+])(?P<h>\d{2}):(?P<m>\d{2})(?::(?P<s>\d{2}))?$")


class GoldenInput(BaseModel):
    """Birth data exactly as entered into the reference software."""

    model_config = _STRICT

    date: dt.date
    time: dt.time
    place: str
    latitude: float
    longitude: float
    utc_offset: dt.timedelta = Field(description='Offset JH used, e.g. "+05:30" or "+05:53:28".')

    @field_validator("latitude", mode="before")
    @classmethod
    def _parse_latitude(cls, value: Any) -> float:
        return _coordinate(value, "lat")

    @field_validator("longitude", mode="before")
    @classmethod
    def _parse_longitude(cls, value: Any) -> float:
        return _coordinate(value, "lon")

    @field_validator("utc_offset", mode="before")
    @classmethod
    def _parse_utc_offset(cls, value: Any) -> dt.timedelta:
        match = _UTC_OFFSET.match(value) if isinstance(value, str) else None
        if match is None:
            raise ValueError('expected a signed offset like "+05:30", "-04:00" or "+05:53:28"')
        hours, minutes, seconds = int(match["h"]), int(match["m"]), int(match["s"] or 0)
        if hours > 14 or minutes >= 60 or seconds >= 60:
            raise ValueError(f"offset out of range: {value!r}")
        delta = dt.timedelta(hours=hours, minutes=minutes, seconds=seconds)
        return -delta if match["sign"] == "-" else delta


def _coordinate(value: Any, axis: Axis) -> float:
    if not isinstance(value, str | int | float):
        raise ValueError(f"expected a coordinate, got {value!r}")
    return parse_coordinate(value, axis)


class GoldenReference(BaseModel):
    """Which software, version and settings produced the expected values, and who checked them."""

    model_config = ConfigDict(extra="forbid", frozen=True, coerce_numbers_to_str=True)

    software: str
    version: str
    profile: str
    verified_by: str | None = None
    verified_on: dt.date | None = None


class GoldenPosition(BaseModel):
    """A body's sidereal position: sign plus degrees *within* the sign (0 ≤ deg < 30)."""

    model_config = _STRICT

    sign: str
    deg: float
    nakshatra: str | None = None
    pada: int | None = Field(default=None, ge=1, le=4)
    retro: bool | None = None
    navamsa: str | None = Field(default=None, description="D9 sign")
    dignity: str | None = None
    """E.g. exalted, moolatrikona, own, great friend, friend, neutral, enemy, great enemy."""
    combust: bool | None = None
    bhava: int | None = Field(default=None, ge=1, le=12)
    """House in the bhava (house) chart, which can differ from the rasi-chart house."""

    @field_validator("deg", mode="before")
    @classmethod
    def _parse_deg(cls, value: Any) -> Any:
        return parse_dms(value) if isinstance(value, str) else value

    @field_validator("deg")
    @classmethod
    def _deg_within_sign(cls, value: float) -> float:
        if not 0 <= value < 30:
            raise ValueError(f"degrees within a sign must be in [0, 30), got {value}")
        return value


class GoldenPanchanga(BaseModel):
    model_config = _STRICT

    sunrise: dt.time | None = None
    sunset: dt.time | None = None
    tithi: str | None = None
    tithi_left_pct: float | None = Field(default=None, ge=0, le=100)
    vara: str | None = None
    nakshatra: str | None = None
    nakshatra_left_pct: float | None = Field(default=None, ge=0, le=100)
    yoga: str | None = None
    karana: str | None = None


class GoldenDashaBalance(BaseModel):
    model_config = _STRICT

    lord: str
    years: int = Field(ge=0)
    months: int = Field(ge=0, le=11)
    days: int = Field(ge=0, le=31)


class GoldenDashaPeriod(BaseModel):
    model_config = _STRICT

    lord: str
    start: dt.datetime | dt.date
    """Local date, or local date and time ("2026-11-18 17:20:57") when JH shows times."""


class GoldenAntarPeriod(BaseModel):
    model_config = _STRICT

    maha: str
    lord: str
    start: dt.date


class GoldenVimshottari(BaseModel):
    model_config = _STRICT

    balance_at_birth: GoldenDashaBalance | None = None
    maha: list[GoldenDashaPeriod] = Field(default_factory=list)
    antar: list[GoldenAntarPeriod] = Field(default_factory=list)
    years_shift: int = Field(default=0, ge=0, multiple_of=120)
    """JH can list a later 120-year cycle; its dates are then this many dasha years later."""


class GoldenAshtakavarga(BaseModel):
    """Bindus per sign in order Aries..Pisces."""

    model_config = _STRICT

    bav: dict[str, list[int]] = Field(default_factory=dict)
    sav: list[int] = Field(default_factory=list)

    @field_validator("sav")
    @classmethod
    def _sav_twelve(cls, value: list[int]) -> list[int]:
        if value and len(value) != 12:
            raise ValueError("sav must list 12 signs (Aries..Pisces)")
        return value

    @field_validator("bav")
    @classmethod
    def _bav_twelve(cls, value: dict[str, list[int]]) -> dict[str, list[int]]:
        bad = [name for name, row in value.items() if len(row) != 12]
        if bad:
            raise ValueError(f"bav rows must list 12 signs (Aries..Pisces): {bad}")
        return value


class GoldenExpected(BaseModel):
    """Expected values. Every section is optional so charts can be filled in gradually."""

    model_config = _STRICT

    ascendant: GoldenPosition | None = None
    planets: dict[str, GoldenPosition] = Field(default_factory=dict)
    panchanga: GoldenPanchanga | None = None
    vimshottari: GoldenVimshottari | None = None
    vargas: dict[str, dict[str, str]] = Field(default_factory=dict)
    """Divisional-chart signs, e.g. {"D9": {"Lagna": "Virgo", "Sun": "Leo"}}."""
    ashtakavarga: GoldenAshtakavarga | None = None

    @field_validator("vargas")
    @classmethod
    def _varga_keys(cls, value: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
        bad = [key for key in value if not re.fullmatch(r"D[1-9][0-9]*", key)]
        if bad:
            raise ValueError(f"varga keys must look like D9, D60; got {bad}")
        return value


class GoldenChart(BaseModel):
    model_config = _STRICT

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    note: str = ""
    input: GoldenInput
    reference: GoldenReference
    expected: GoldenExpected = Field(default_factory=GoldenExpected)

    @model_validator(mode="after")
    def _maha_dashas_in_order(self) -> Self:
        maha = self.expected.vimshottari.maha if self.expected.vimshottari else []
        starts = [
            p.start if isinstance(p.start, dt.datetime) else dt.datetime.combine(p.start, dt.time())
            for p in maha
        ]
        if starts != sorted(starts):
            raise ValueError("vimshottari.maha periods must be listed in chronological order")
        return self


# --------------------------------------------------------------------------- loading


def load_golden(path: Path, *, check_id_matches_filename: bool = True) -> GoldenChart:
    """Load and validate one golden-chart file. Raises :class:`GoldenChartError` naming the file.

    ``check_id_matches_filename=False`` is only for validating the template itself.
    """
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=_GoldenYamlLoader)
    except (OSError, yaml.YAMLError) as exc:
        raise GoldenChartError(f"{path.name}: cannot read YAML: {exc}") from exc

    if not isinstance(data, dict):
        raise GoldenChartError(f"{path.name}: top level must be a mapping of keys")

    try:
        chart = GoldenChart.model_validate(data)
    except ValidationError as exc:
        raise GoldenChartError(f"{path.name}: {exc}") from exc

    if check_id_matches_filename and chart.id != path.stem:
        raise GoldenChartError(f"{path.name}: id {chart.id!r} does not match file name")
    return chart


def load_golden_dir(directory: Path) -> list[GoldenChart]:
    """Load every ``*.yaml`` golden chart in ``directory``, sorted by id, skipping ``_``-files."""
    return [
        load_golden(path)
        for path in sorted(directory.glob("*.yaml"))
        if not path.name.startswith("_")
    ]
