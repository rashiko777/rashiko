"""Formatting of values for reports. Pure functions, no locale surprises."""

import datetime as dt
import math

from jyotish_engine.domain import Rashi

SIGN_ABBREVIATIONS: dict[Rashi, str] = dict(
    zip(
        Rashi, ("Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"), strict=True
    )
)
"""Two-letter sign abbreviations as used by Jagannatha Hora."""


def dms(degrees: float) -> str:
    """Degrees, minutes, seconds, truncated (never rounds 29°59'59.9" up to 30°)."""
    total = math.floor(abs(degrees) * 3600 + 1e-7)
    d, rest = divmod(total, 3600)
    m, s = divmod(rest, 60)
    sign = "-" if degrees < 0 else ""
    return f"{sign}{d}° {m:02d}′ {s:02d}″"


def coordinate(value: float, positive: str, negative: str) -> str:
    """E.g. 18.5333 -> 18° 32′ N."""
    total = round(abs(value) * 60)
    d, m = divmod(total, 60)
    return f"{d}° {m:02d}′ {positive if value >= 0 else negative}"


def utc_offset(offset: dt.timedelta) -> str:
    minutes = round(offset.total_seconds() / 60)
    sign = "+" if minutes >= 0 else "-"
    h, m = divmod(abs(minutes), 60)
    return f"UTC{sign}{h:02d}:{m:02d}"


_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def date(value: dt.date) -> str:
    """E.g. 18 Nov 2026 (independent of the system locale)."""
    return f"{value.day} {_MONTHS[value.month - 1]} {value.year}"


def percent(fraction: float) -> str:
    return f"{fraction * 100:.2f}%"
