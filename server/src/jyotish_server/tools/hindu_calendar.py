"""A month of the Hindu calendar for a place: each day's tithi, nakshatra, yoga, sunrise and
sunset, its lunar month and Samvat year, and the day's festivals and observances.

- The day's tithi, nakshatra and yoga are those at sunrise (udaya), as printed panchangs list
  them, with the time each ends.
- Lunar months are amanta (new moon to new moon, named by the Sun's sign at the start; see
  ``festivals``). In the purnimanta reckoning of North India a month runs from full moon to full
  moon, so its dark half (Krishna paksha) carries the name of the amanta month that follows.
  Both names are given.
- Vikram Samvat and Shaka years begin with Chaitra (the amanta month beginning near the March
  equinox): Vikram = the year + 57 from then, Shaka = the year - 78.
- Ekadashi, Purnima and Amavasya are marked by the tithi at sunrise. Ekadashi follows the Smarta
  rule of the printed panchangs: held at two sunrises, the second day; held at none, the day it
  falls in (Vaishnava Ekadashi can fall a day later). A Sankranti is the day the Sun enters a
  sidereal sign, or the next day when it does so after sunset.
"""

import calendar as gregorian
import datetime as dt
from typing import Final

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import julian_day_ut, load_zone, utc_from_julian_day
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.panchanga import parse_tithi
from jyotish_engine.profile import CalculationProfile
from jyotish_server.tools.festivals import MONTHS, LunarMonth, festivals, lunar_months
from jyotish_server.tools.panchang import daily_panchang, sun_times

_FROZEN = ConfigDict(frozen=True)

MARKS: Final[dict[int, str]] = {11: "Ekadashi", 26: "Ekadashi", 15: "Purnima", 30: "Amavasya"}
NEW_YEAR: Final = "Ugadi and Gudi Padwa"


class CalendarDay(BaseModel):
    model_config = _FROZEN

    date: dt.date
    weekday: str
    """e.g. "Mon"."""
    sunrise: str
    sunset: str
    tithi: str
    """At sunrise, e.g. "Krishna Dashami" or "Purnima"."""
    tithi_number: int
    """1-15 Shukla (15 Purnima), 16-30 Krishna (30 Amavasya)."""
    tithi_until: str
    nakshatra: str
    nakshatra_until: str
    yoga: str
    moon_sign: str
    month: str
    """Purnimanta (North India), e.g. "Pausha" or "Adhika Jyeshtha"."""
    month_amanta: str
    """Amanta (South and West India)."""
    vikram_samvat: int
    shaka_samvat: int
    marks: tuple[str, ...]
    """Ekadashi, Purnima, Amavasya, Sankranti."""
    festivals: tuple[str, ...]


class MonthCalendar(BaseModel):
    model_config = _FROZEN

    place: str
    timezone: str
    year: int
    month: int
    label: str
    """e.g. "December 2026"."""
    samvat: str
    """e.g. "Vikram Samvat 2083, Shaka 1948"."""
    lunar_months: str
    """The purnimanta months the Gregorian month spans, e.g. "Margashirsha and Pausha"."""
    adhika: tuple[str, ...]
    days: tuple[CalendarDay, ...]


def _month_at(months: tuple[LunarMonth, ...], jd: float) -> int:
    return next(i for i, m in enumerate(months) if m.start <= jd < m.stop)


def _years(lunar_year: int) -> tuple[int, int]:
    return lunar_year + 57, lunar_year - 78


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def month_calendar(
    *,
    year: int,
    month: int,
    place: str,
    latitude: float,
    longitude: float,
    timezone: str,
    ephemeris: Ephemeris,
    profile: CalculationProfile,
) -> MonthCalendar:
    zone = load_zone(timezone)
    first = dt.date(year, month, 1)
    last = dt.date(year, month, gregorian.monthrange(year, month)[1])
    # Lunar months from Chaitra of the year before (for the Samvat) to after the month.
    months = lunar_months(
        julian_day_ut(dt.datetime(year - 1, 2, 1, tzinfo=dt.UTC)),
        # two full months past the last day, for the purnimanta name of its dark half
        julian_day_ut(dt.datetime.combine(last, dt.time(0), tzinfo=dt.UTC)) + 75,
        ephemeris,
        profile,
    )
    found = festivals(
        year=year, place=place, latitude=latitude, longitude=longitude, timezone=timezone,
        ephemeris=ephemeris, profile=profile,
    ).festivals  # fmt: skip
    on_day = {f.date: f.name for f in found}
    # The Samvat year turns on Chaitra Shukla Pratipada, the day of Ugadi and Gudi Padwa.
    new_year = next(f.date for f in found if f.name == NEW_YEAR)

    def lon(jd: float, graha: Graha) -> float:
        return ephemeris.position(jd, graha, profile).longitude

    def tithi_at(jd: float) -> int:
        return int(((lon(jd, Graha.MOON) - lon(jd, Graha.SUN)) % 360) // 12) + 1

    one = dt.timedelta(days=1)
    span = [first - one + one * i for i in range((last - first).days + 3)]  # a day either side
    times = {
        d: sun_times(
            latitude=latitude,
            longitude=longitude,
            zone=zone,
            day=d,
            ephemeris=ephemeris,
            profile=profile,
        )[:3]
        for d in span
    }
    tithi = {d: tithi_at(times[d][0]) for d in span}

    marks: dict[dt.date, list[str]] = {d: [] for d in span}
    for d in span[1:-1]:
        before, now, after = tithi[d - one], tithi[d], tithi[d + one]
        for target, name in MARKS.items():
            # Held at two sunrises, Ekadashi is kept on the second (Purnima and Amavasya are
            # marked on the first); held at none (kshaya), on the day it falls in.
            reach = after if after >= now else after + 30
            skipped = now < target < reach or now < target + 30 < reach
            held = after != target if name == "Ekadashi" else before != target
            if (now == target and held) or skipped:
                marks[d].append(name)
    for d in span[:-1]:
        sunrise, sunset, next_sunrise = times[d]
        if int(lon(sunrise, Graha.SUN) // 30) == int(lon(next_sunrise, Graha.SUN) // 30):
            continue
        lo, hi = sunrise, next_sunrise
        while hi - lo > 1e-4:
            mid = (lo + hi) / 2
            lo, hi = (
                (mid, hi)
                if int(lon(mid, Graha.SUN) // 30) == int(lon(lo, Graha.SUN) // 30)
                else (lo, mid)
            )
        sign = Rashi.of(lon(next_sunrise, Graha.SUN))
        # after sunset, the Sankranti is kept the next day (as Makar Sankranti is)
        marks[d if hi <= sunset else d + one].append(
            f"Sankranti: the Sun enters {sign.english} ({sign.sanskrit})"
        )

    days = []
    for day in span[1:-1]:
        p = daily_panchang(
            place=place, latitude=latitude, longitude=longitude, timezone=timezone,
            day=day, ephemeris=ephemeris, profile=profile,
        )  # fmt: skip
        sunrise = times[day][0]
        number = parse_tithi(p.tithi[0].name)
        at = _month_at(months, sunrise)
        amanta = months[at]
        # The dark half of a purnimanta month comes before the amanta month of its name.
        purnimanta = months[at + 1] if number > 15 else amanta
        vikram, shaka = _years(year if day >= new_year else year - 1)
        days.append(
            CalendarDay(
                date=day,
                weekday=day.strftime("%a"),
                sunrise=p.sunrise,
                sunset=p.sunset,
                tithi=p.tithi[0].name,
                tithi_number=number,
                tithi_until=p.tithi[0].until,
                nakshatra=p.nakshatra[0].name,
                nakshatra_until=p.nakshatra[0].until,
                yoga=p.yoga[0].name,
                moon_sign=p.moon_sign[0].name,
                month=purnimanta.name,
                month_amanta=amanta.name,
                vikram_samvat=vikram,
                shaka_samvat=shaka,
                marks=tuple(marks[day]),
                festivals=(on_day[day],) if day in on_day else (),
            )
        )

    vikrams = list(dict.fromkeys(d.vikram_samvat for d in days))
    if len(vikrams) == 1:
        samvat = f"Vikram Samvat {vikrams[0]}, Shaka {days[0].shaka_samvat}"
    else:
        new = next(d for d in days if d.vikram_samvat == vikrams[1])
        samvat = (
            f"Vikram Samvat {vikrams[0]} (Shaka {days[0].shaka_samvat}) until "
            f"{(new.date - dt.timedelta(days=1)).day} {new.date:%B}; Vikram Samvat {vikrams[1]} "
            f"(Shaka {new.shaka_samvat}) from {new.date.day} {new.date:%B}"
        )
    local = {m: utc_from_julian_day(m.start).astimezone(zone).date() for m in months}
    adhika = tuple(
        f"Adhika {MONTHS[m.index]} ({local[m].day} {local[m]:%b} to "
        f"{utc_from_julian_day(m.stop).astimezone(zone).date():%-d %b})"
        for m in months
        if m.adhika
        and local[m] <= last
        and utc_from_julian_day(m.stop).astimezone(zone).date() >= first
    )
    return MonthCalendar(
        place=place,
        timezone=timezone,
        year=year,
        month=month,
        label=f"{first:%B} {year}",
        samvat=samvat,
        lunar_months=_and(list(dict.fromkeys(d.month for d in days))),
        adhika=adhika,
        days=tuple(days),
    )
