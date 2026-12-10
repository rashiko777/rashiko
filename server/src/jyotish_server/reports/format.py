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


def dms(degrees: float, *, hundredths: bool = False) -> str:
    """Degrees, minutes, seconds, truncated (never rounds 29°59'59.9" up to 30°): "7° 55′ 08″".
    With ``hundredths``, the technical detail: "7° 55′ 08.40″".

    Display only (docs/adr/0015-precision-standard.md): calculations always use the full-precision
    longitude; nothing is rounded before a sign, nakshatra, pada, varga or dasha is worked out."""
    scale = 360000 if hundredths else 3600
    total = math.floor(abs(degrees) * scale + 1e-7)
    whole, fraction = divmod(total, 100) if hundredths else (total, 0)
    d, rest = divmod(whole, 3600)
    m, s = divmod(rest, 60)
    sign = "-" if degrees < 0 else ""
    seconds = f"{s:02d}.{fraction:02d}" if hundredths else f"{s:02d}"
    return f"{sign}{d}° {m:02d}′ {seconds}″"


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
