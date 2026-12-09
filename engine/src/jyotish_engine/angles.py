"""Parsing of human-entered angles.

Astrology software (and people) write angles in many styles: ``12°34'56"``, ``12:34:56``,
``18N58`` (Jagannatha Hora style coordinates), ``18°58'N``. These helpers turn them into
decimal degrees and reject anything ambiguous or out of range.
"""

import math
import re
from typing import Literal

Axis = Literal["lat", "lon"]

_DMS = re.compile(
    r"""
    ^\s*(?P<sign>[-+])?\s*
    (?P<d>\d+)\s*(?:°|:|\s)\s*
    (?P<m>\d+)\s*(?:['′]|:|\s)?\s*
    (?:(?P<s>\d+(?:\.\d+)?)\s*["″]?)?
    \s*$
    """,
    re.VERBOSE,
)

# Hemisphere between degrees and minutes, e.g. 18N58, 18 N 58' 30"  (Jagannatha Hora style)
_COORD_INFIX = re.compile(
    r"""^(?P<d>\d+)\s*(?P<h>[NSEW])\s*(?P<m>\d+)\s*['′]?\s*(?:(?P<s>\d+(?:\.\d+)?)\s*["″]?)?$""",
    re.IGNORECASE,
)
# Hemisphere as suffix, e.g. 18°58'N, 46°38'30"W
_COORD_SUFFIX = re.compile(
    r"""^(?P<d>\d+)\s*°\s*(?P<m>\d+)\s*['′]\s*(?:(?P<s>\d+(?:\.\d+)?)\s*["″])?\s*(?P<h>[NSEW])$""",
    re.IGNORECASE,
)

# Plain decimal only. Never use bare float(): it would read "72E49" as 72 x 10^49.
_DECIMAL = re.compile(r"^[-+]?\d+(?:\.\d+)?$")

_AXIS_LIMIT: dict[Axis, float] = {"lat": 90.0, "lon": 180.0}
_AXIS_HEMISPHERES: dict[Axis, dict[str, int]] = {
    "lat": {"N": 1, "S": -1},
    "lon": {"E": 1, "W": -1},
}


def _combine(degrees: str, minutes: str, seconds: str | None) -> float | None:
    """Return decimal degrees, or None if minutes/seconds are out of range."""
    m = int(minutes)
    s = float(seconds) if seconds is not None else 0.0
    if m >= 60 or s >= 60:
        return None
    return int(degrees) + m / 60 + s / 3600


def parse_dms(text: str) -> float:
    """Parse a degrees-minutes[-seconds] string into decimal degrees.

    Accepts ``°``/``'``/``"`` marks (ASCII or typographic), colons, or spaces as separators.
    Seconds are optional and may have decimals. A leading ``-`` makes the result negative.
    """
    match = _DMS.match(text)
    if match is None:
        raise ValueError(f"Unrecognised angle: {text!r}")
    value = _combine(match["d"], match["m"], match["s"])
    if value is None:
        raise ValueError(f"Minutes and seconds of an angle must be below 60: {text!r}")
    return -value if match["sign"] == "-" else value


def _check_range(value: float, axis: Axis, original: object) -> float:
    limit = _AXIS_LIMIT[axis]
    if not math.isfinite(value) or not -limit <= value <= limit:
        raise ValueError(f"{axis} coordinate out of range ±{limit}: {original!r}")
    return value


def parse_coordinate(value: str | float, axis: Axis) -> float:
    """Parse a latitude (``axis="lat"``) or longitude (``axis="lon"``) into signed decimal degrees.

    North and East are positive; South and West negative. Accepts numbers, decimal strings,
    ``18N58``-style (hemisphere between degrees and minutes) and ``18°58'N``-style strings.
    """
    if isinstance(value, bool):
        raise ValueError(f"Invalid coordinate: {value!r}")
    if isinstance(value, int | float):
        return _check_range(float(value), axis, value)

    text = value.strip()
    if _DECIMAL.match(text):
        return _check_range(float(text), axis, value)

    match = _COORD_INFIX.match(text) or _COORD_SUFFIX.match(text)
    if match is None:
        raise ValueError(f"Unrecognised {axis} coordinate: {value!r}")

    hemisphere = match["h"].upper()
    direction = _AXIS_HEMISPHERES[axis].get(hemisphere)
    if direction is None:
        raise ValueError(
            f"Hemisphere {hemisphere!r} is not valid for a {axis} coordinate: {value!r}"
        )

    magnitude = _combine(match["d"], match["m"], match["s"])
    if magnitude is None:
        raise ValueError(f"Minutes and seconds of a coordinate must be below 60: {value!r}")
    return _check_range(direction * magnitude, axis, value)
