"""The daily panchang for a place and date: the five limbs (vara, tithi, nakshatra, yoga, karana)
with the times each one ends, sunrise and sunset, and the day's Rahu Kaal, Yamaganda, Gulika and
Abhijit muhurta. Computed from the same ephemeris and settings as the reports.

The Vedic day runs from sunrise to the next sunrise; every limb running at any moment of it is
listed with the time it ends (which may fall after the next sunrise, as printed panchangs show).
"""

import datetime as dt
from collections.abc import Callable
from typing import Final

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import julian_day_ut, load_zone, utc_from_julian_day
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.nakshatra import nakshatra_position
from jyotish_engine.panchanga import Vara, karana_of, tithi_of, yoga_of
from jyotish_engine.profile import CalculationProfile, SunriseDefinition

_FROZEN = ConfigDict(frozen=True)

STEP_DAYS: Final = 1 / 48
"""Search step (30 minutes): every limb lasts hours, so none is skipped between two steps."""
PRECISION_DAYS: Final = 1 / 86400 * 20
"""End times are found to within 20 seconds and shown to the minute."""

# Which eighth of the daytime (1-8, from sunrise) each period takes, by weekday (Sunday first).
RAHU_KAAL: Final = (8, 2, 7, 5, 6, 4, 3)
YAMAGANDA: Final = (5, 4, 3, 2, 1, 7, 6)
GULIKA: Final = (7, 6, 5, 4, 3, 2, 1)


class Limb(BaseModel):
    model_config = _FROZEN

    name: str
    until: str
    """e.g. "14:05", or "06:12 on 11 Dec" when it ends on a later date."""


class Period(BaseModel):
    model_config = _FROZEN

    start: str
    end: str


class DailyPanchang(BaseModel):
    model_config = _FROZEN

    place: str
    date: dt.date
    date_label: str
    """e.g. "Thursday, 10 December 2026"."""
    timezone: str
    vara: str
    """e.g. "Thursday (Guruvara)"."""
    sunrise: str
    sunset: str
    tithi: tuple[Limb, ...]
    nakshatra: tuple[Limb, ...]
    yoga: tuple[Limb, ...]
    karana: tuple[Limb, ...]
    moon_sign: tuple[Limb, ...]
    sun_sign: str
    rahu_kaal: Period
    yamaganda: Period
    gulika: Period
    abhijit: Period


class PanchangError(ValueError):
    """The date or place cannot be calculated (e.g. no sunrise near the poles)."""


def labeller(zone: dt.tzinfo, day: dt.date) -> Callable[[float], str]:
    def label(jd: float) -> str:
        local = (utc_from_julian_day(jd) + dt.timedelta(seconds=30)).astimezone(zone)
        clock = local.strftime("%H:%M")
        return clock if local.date() == day else f"{clock} on {local.day} {local.strftime('%b')}"

    return label


def _limbs(
    value: Callable[[float], str], start: float, end: float, label: Callable[[float], str]
) -> tuple[Limb, ...]:
    """Each value running between ``start`` and ``end`` with the moment it ends (the last one's
    end may come after ``end``)."""
    limbs: list[Limb] = []
    jd, current = start, value(start)
    while True:
        probe = jd
        while value(probe + STEP_DAYS) == current:
            probe += STEP_DAYS
            if probe - jd > 3:  # from this limb's own start: the Moon holds a sign ~2.5 days
                raise PanchangError("no change found within three days")
        lo, hi = probe, probe + STEP_DAYS
        while hi - lo > PRECISION_DAYS:
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if value(mid) == current else (lo, mid)
        limbs.append(Limb(name=current, until=label(hi)))
        if hi >= end:
            return tuple(limbs)
        jd, current = hi, value(hi + PRECISION_DAYS)


def _period(sunrise: float, sunset: float, eighth: int, label: Callable[[float], str]) -> Period:
    part = (sunset - sunrise) / 8
    return Period(start=label(sunrise + (eighth - 1) * part), end=label(sunrise + eighth * part))


def sun_times(
    *,
    latitude: float,
    longitude: float,
    zone: dt.tzinfo,
    day: dt.date,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    previous_sunset: bool = False,
) -> tuple[float, ...]:
    """Sunrise, sunset and the next sunrise of the Vedic day starting on ``day`` (Julian days,
    UT); with ``previous_sunset``, the sunset before that sunrise as well (fourth)."""
    # Sunrise as printed panchangs give it (the Sun's top edge, with refraction); the reports use
    # the profile's own definition (Jagannatha Hora's) for the Vedic day of a birth.
    risen = profile.model_copy(update={"sunrise": SunriseDefinition.UPPER_LIMB_REFRACTION})
    midnight = julian_day_ut(dt.datetime.combine(day, dt.time(0), tzinfo=zone))
    try:
        sunrise = ephemeris.next_sunrise(midnight, latitude, longitude, risen)
        sunset = ephemeris.next_sunset(sunrise, latitude, longitude, risen)
        next_sunrise = ephemeris.next_sunrise(sunrise + 0.01, latitude, longitude, risen)
        before = (
            (ephemeris.next_sunset(sunrise - 0.9, latitude, longitude, risen),)
            if previous_sunset
            else ()
        )
    except Exception as exc:  # e.g. polar day or night: no sunrise to count the day from
        raise PanchangError(
            "sunrise and sunset cannot be calculated for this place and date"
        ) from exc
    if next_sunrise - sunrise > 1.5 or (before and sunrise - before[0] > 1):
        raise PanchangError("sunrise and sunset cannot be calculated for this place and date")
    return (sunrise, sunset, next_sunrise, *before)


def daily_panchang(
    *,
    place: str,
    latitude: float,
    longitude: float,
    timezone: str,
    day: dt.date,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
) -> DailyPanchang:
    zone = load_zone(timezone)
    sunrise, sunset, next_sunrise = sun_times(
        latitude=latitude, longitude=longitude, zone=zone, day=day,
        ephemeris=ephemeris, profile=profile,
    )  # fmt: skip
    label = labeller(zone, day)

    def sun_moon(jd: float) -> tuple[float, float]:
        p = ephemeris.positions(jd, profile)
        return p[Graha.SUN].longitude, p[Graha.MOON].longitude

    def tithi(jd: float) -> str:
        return tithi_of(*sun_moon(jd)).display

    def nakshatra(jd: float) -> str:
        return nakshatra_position(sun_moon(jd)[1]).nakshatra.english

    def yoga(jd: float) -> str:
        return yoga_of(*sun_moon(jd)).yoga.english

    def karana(jd: float) -> str:
        return karana_of(*sun_moon(jd)).value

    def moon_sign(jd: float) -> str:
        return Rashi.of(sun_moon(jd)[1]).english

    vara = Vara((day.weekday() + 1) % 7)
    muhurta = (sunset - sunrise) / 15
    sun = Rashi.of(sun_moon(sunrise)[0])
    return DailyPanchang(
        place=place,
        date=day,
        date_label=f"{day.strftime('%A')}, {day.day} {day.strftime('%B')} {day.year}",
        timezone=timezone,
        vara=f"{vara.english} ({vara.name.title()})",
        sunrise=label(sunrise),
        sunset=label(sunset),
        tithi=_limbs(tithi, sunrise, next_sunrise, label),
        nakshatra=_limbs(nakshatra, sunrise, next_sunrise, label),
        yoga=_limbs(yoga, sunrise, next_sunrise, label),
        karana=_limbs(karana, sunrise, next_sunrise, label),
        moon_sign=_limbs(moon_sign, sunrise, next_sunrise, label),
        sun_sign=f"{sun.english} ({sun.sanskrit})",
        rahu_kaal=_period(sunrise, sunset, RAHU_KAAL[vara], label),
        yamaganda=_period(sunrise, sunset, YAMAGANDA[vara], label),
        gulika=_period(sunrise, sunset, GULIKA[vara], label),
        abhijit=Period(start=label(sunrise + 7 * muhurta), end=label(sunrise + 8 * muhurta)),
    )
