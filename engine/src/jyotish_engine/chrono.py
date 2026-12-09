"""Birth-time normalisation: local wall-clock time -> UTC -> Julian Day (UT).

Time-zone history comes from the ``tzdata`` package pinned in ``uv.lock`` — never from the operating
system — so a chart computed on a laptop and on the server, today or in five years, gives the same
UTC instant. The tz database version is recorded on every :class:`BirthMoment`.

The engine never guesses:

* a wall-clock time inside a daylight-saving *gap* (it never happened) raises
  :class:`NonexistentLocalTimeError`;
* a time inside an *overlap* (it happened twice) raises :class:`AmbiguousLocalTimeError` unless the
  caller passes ``fold`` (0 = first occurrence, 1 = second), mirroring :pep:`495`.

Some historical local times (e.g. Bombay Time +4:51 until 1955, Calcutta Time) are not modelled
by the IANA database; for those, callers use :func:`resolve_fixed_offset` with the offset used.

Julian Days are in Universal Time. ΔT (UT -> TT) is applied by the ephemeris, not here. The
difference between UTC and UT1 (< 0.9 s) is negligible for astrology.
"""

import datetime as dt
import re
from functools import lru_cache
from importlib import resources
from typing import Literal
from zoneinfo import ZoneInfo

import tzdata
from pydantic import BaseModel, ConfigDict

UTC = dt.UTC
Fold = Literal[0, 1]

_J2000 = dt.datetime(2000, 1, 1, 12, tzinfo=UTC)
_JD_J2000 = 2451545.0
_GREGORIAN_START = dt.datetime(1582, 10, 15, tzinfo=UTC)
_MAX_OFFSET = dt.timedelta(hours=14)
_TZ_KEY = re.compile(r"^[A-Za-z0-9_+\-]+(?:/[A-Za-z0-9_+\-]+)*$")


class UnknownTimezoneError(ValueError):
    """The IANA time-zone name is not in the bundled tz database."""


class NonexistentLocalTimeError(ValueError):
    """The wall-clock time was skipped by a clock change (e.g. spring-forward)."""


class AmbiguousLocalTimeError(ValueError):
    """The wall-clock time occurred twice (e.g. fall-back). Pass ``fold`` to choose."""

    def __init__(self, message: str, offsets: tuple[dt.timedelta, dt.timedelta]) -> None:
        super().__init__(message)
        self.offsets = offsets
        """UTC offsets of the (first, second) occurrence."""


class BirthMoment(BaseModel):
    """A birth instant, normalised. Keeps the original input for audit and reproducibility."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    local_date: dt.date
    local_time: dt.time
    tz_source: str
    """IANA zone name, or ``"fixed"`` when an explicit offset was supplied."""
    tzdata_version: str | None
    """IANA tz database version used (None for fixed offsets)."""
    utc_offset: dt.timedelta
    utc: dt.datetime
    jd_ut: float


# --------------------------------------------------------------------------- Julian Day


def julian_day_ut(moment: dt.datetime) -> float:
    """Julian Day (Universal Time) of a timezone-aware datetime, Gregorian calendar.

    Computed as an exact offset from J2000.0 (2000-01-01 12:00 UT = JD 2451545.0).
    """
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError("julian_day_ut requires a timezone-aware datetime")
    utc = moment.astimezone(UTC)
    if utc < _GREGORIAN_START:
        raise ValueError(
            "Dates before the Gregorian calendar reform (1582-10-15) are not supported"
        )
    delta = utc - _J2000
    return _JD_J2000 + delta.days + (delta.seconds + delta.microseconds / 1_000_000) / 86_400


def utc_from_julian_day(jd_ut: float) -> dt.datetime:
    """Inverse of :func:`julian_day_ut` (UTC, microsecond resolution)."""
    return _J2000 + dt.timedelta(days=jd_ut - _JD_J2000)


# --------------------------------------------------------------------------- time zones


@lru_cache(maxsize=512)
def _zone(name: str) -> ZoneInfo:
    """Load a zone strictly from the pinned ``tzdata`` package (never the OS database)."""
    if not _TZ_KEY.match(name):
        raise UnknownTimezoneError(f"Invalid time-zone name: {name!r}")
    resource = resources.files("tzdata").joinpath("zoneinfo", *name.split("/"))
    try:
        with resource.open("rb") as fh:
            return ZoneInfo.from_file(fh, key=name)
    except (FileNotFoundError, IsADirectoryError, ValueError) as exc:
        raise UnknownTimezoneError(f"Unknown time-zone: {name!r}") from exc


def load_zone(name: str) -> ZoneInfo:
    """An IANA zone from the pinned ``tzdata`` package, e.g. for showing dates in the birth zone."""
    return _zone(name)


def _wall_clock(moment: dt.datetime) -> tuple[dt.date, dt.time]:
    return moment.date(), moment.time()


def resolve_local_time(
    local_date: dt.date,
    local_time: dt.time,
    tz: str,
    *,
    fold: Fold | None = None,
) -> BirthMoment:
    """Convert a wall-clock birth time in IANA zone ``tz`` to a :class:`BirthMoment`.

    Raises :class:`NonexistentLocalTimeError` for times in a clock-change gap and
    :class:`AmbiguousLocalTimeError` for times in an overlap when ``fold`` is not given.
    """
    zone = _zone(tz)
    if local_time.tzinfo is not None:
        raise ValueError("local_time must be a wall-clock time without tzinfo")

    first = dt.datetime.combine(local_date, local_time, tzinfo=zone)
    second = first.replace(fold=1)
    wall = (local_date, local_time)

    def round_trips(candidate: dt.datetime) -> bool:
        return _wall_clock(candidate.astimezone(UTC).astimezone(zone)) == wall

    if not round_trips(first) and not round_trips(second):
        raise NonexistentLocalTimeError(
            f"{local_date} {local_time} does not exist in {tz} (skipped by a clock change)"
        )

    offset_first, offset_second = first.utcoffset(), second.utcoffset()
    if offset_first is None or offset_second is None:  # pragma: no cover — aware by construction
        raise RuntimeError(f"Zone {tz} returned no UTC offset")

    if offset_first != offset_second:
        if fold is None:
            raise AmbiguousLocalTimeError(
                f"{local_date} {local_time} occurred twice in {tz}; pass fold=0 (first) or 1 "
                "(second)",
                offsets=(offset_first, offset_second),
            )
        chosen, offset = (first, offset_first) if fold == 0 else (second, offset_second)
    else:
        chosen, offset = first, offset_first

    utc = chosen.astimezone(UTC)
    return BirthMoment(
        local_date=local_date,
        local_time=local_time,
        tz_source=tz,
        tzdata_version=str(tzdata.IANA_VERSION),
        utc_offset=offset,
        utc=utc,
        jd_ut=julian_day_ut(utc),
    )


def resolve_fixed_offset(
    local_date: dt.date, local_time: dt.time, utc_offset: dt.timedelta
) -> BirthMoment:
    """Convert a wall-clock birth time with an explicitly known UTC offset (east positive)."""
    if abs(utc_offset) > _MAX_OFFSET:
        raise ValueError(f"UTC offset out of range ±14h: {utc_offset}")
    if local_time.tzinfo is not None:
        raise ValueError("local_time must be a wall-clock time without tzinfo")

    utc = dt.datetime.combine(local_date, local_time, tzinfo=dt.timezone(utc_offset)).astimezone(
        UTC
    )
    return BirthMoment(
        local_date=local_date,
        local_time=local_time,
        tz_source="fixed",
        tzdata_version=None,
        utc_offset=utc_offset,
        utc=utc,
        jd_ut=julian_day_ut(utc),
    )
