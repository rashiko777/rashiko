"""Transits (gochara) of the slow planets, and Saturn's periods counted from the natal Moon.

Sign changes (ingresses) of Saturn, Jupiter and Rahu are found by stepping through time and
bisecting each change to under a second. The step is never longer than the planet could take to
reach the nearest sign boundary at its fastest, so no change is missed, retrograde returns included.

From Saturn's signs and the Moon's sign at birth:

* **Sade Sati** (seven and a half years): Saturn in the 12th, 1st and 2nd sign from the Moon,
  in three phases of about two and a half years each (rising, peak, setting).
* **Kantaka Shani**: Saturn in the 4th sign from the Moon; **Ashtama Shani**: in the 8th. Together
  these are often called Saturn's *dhaiya* (two and a half years).

Retrograde motion can take Saturn back a sign for a few months; such a return is kept inside the
period (it is shown as its own span) instead of ending it and starting a new one.
"""

import datetime as dt
from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import utc_from_julian_day
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.profile import CalculationProfile

_FROZEN = ConfigDict(frozen=True, extra="forbid")

TRANSIT_GRAHAS: Final = (Graha.SATURN, Graha.JUPITER, Graha.RAHU)
FAST_GRAHAS: Final = (Graha.SUN, Graha.MARS, Graha.MERCURY, Graha.VENUS)
FAST_DAYS: Final = 400.0
"""How far ahead the fast planets are followed (a month-by-month year, with margin)."""
"""Ketu is always in the sign opposite Rahu, so its spans follow from Rahu's."""
MAX_SPEED: Final = {
    Graha.SATURN: 0.15, Graha.JUPITER: 0.26, Graha.RAHU: 0.25,
    Graha.SUN: 1.03, Graha.MARS: 0.8, Graha.MERCURY: 2.25, Graha.VENUS: 1.27,
}  # fmt: skip
"""Degrees per day, above the fastest each ever moves (true node included)."""
_MIN_STEP: Final = 0.25
_PRECISION: Final = 1e-5  # days, under a second
YEAR_DAYS: Final = 365.25
MERGE_GAP_DAYS: Final = 365.0
"""A retrograde return out of a period for less than this does not end it."""


class SignSpan(BaseModel):
    """One stay of a planet in one sign."""

    model_config = _FROZEN

    graha: Graha
    sign: Rashi
    start_jd: float
    end_jd: float
    retrograde_entry: bool
    """The planet entered this sign moving backwards."""

    @property
    def start(self) -> dt.datetime:
        return utc_from_julian_day(self.start_jd)

    @property
    def end(self) -> dt.datetime:
        return utc_from_julian_day(self.end_jd)

    def contains(self, jd: float) -> bool:
        return self.start_jd <= jd < self.end_jd


class SaturnKind(StrEnum):
    SADE_SATI = "Sade Sati"
    KANTAKA = "Kantaka Shani"
    ASHTAMA = "Ashtama Shani"


class Phase(StrEnum):
    RISING = "rising"
    PEAK = "peak"
    SETTING = "setting"
    SINGLE = "single"
    """Kantaka and Ashtama Shani have one sign only."""


PHASE_OF_HOUSE: Final = {12: Phase.RISING, 1: Phase.PEAK, 2: Phase.SETTING}
_KIND_OF_HOUSE: Final = {
    12: SaturnKind.SADE_SATI, 1: SaturnKind.SADE_SATI, 2: SaturnKind.SADE_SATI,
    4: SaturnKind.KANTAKA, 8: SaturnKind.ASHTAMA,
}  # fmt: skip


class PhaseSpan(BaseModel):
    model_config = _FROZEN

    phase: Phase
    house_from_moon: int
    span: SignSpan


class SaturnPeriod(BaseModel):
    """A Sade Sati, Kantaka or Ashtama Shani period, from Saturn's first entry to its last exit."""

    model_config = _FROZEN

    kind: SaturnKind
    start_jd: float
    end_jd: float
    phases: tuple[PhaseSpan, ...]
    """Each stay in a counted sign, in time order (a retrograde return shows as an extra stay)."""

    @property
    def start(self) -> dt.datetime:
        return utc_from_julian_day(self.start_jd)

    @property
    def end(self) -> dt.datetime:
        return utc_from_julian_day(self.end_jd)

    def contains(self, jd: float) -> bool:
        return self.start_jd <= jd < self.end_jd


class Transits(BaseModel):
    model_config = _FROZEN

    start_jd: float
    end_jd: float
    moon_sign: Rashi
    spans: dict[Graha, tuple[SignSpan, ...]]
    """Saturn, Jupiter, Rahu and Ketu from ``start_jd`` to ``end_jd`` (first and last cut there)."""
    saturn_periods: tuple[SaturnPeriod, ...]
    fast: dict[Graha, tuple[SignSpan, ...]] = {}
    """The Sun, Mars, Mercury and Venus for ``FAST_DAYS`` from ``fast_from_jd`` (when given)."""

    def sign_at(self, graha: Graha, jd: float) -> SignSpan:
        for span in self.spans[graha]:
            if span.contains(jd):
                return span
        raise ValueError(f"{jd} is outside the transit range")


def house_from(sign: Rashi, reference: Rashi) -> int:
    return (int(sign) - int(reference)) % 12 + 1


def _sign_of(longitude: float) -> Rashi:
    return Rashi(int(longitude // 30) % 12)


def sign_spans(
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    graha: Graha,
    start_jd: float,
    end_jd: float,
) -> tuple[SignSpan, ...]:
    """Every sign ``graha`` occupies between ``start_jd`` and ``end_jd``, with exact changes."""
    top = MAX_SPEED[graha]

    def at(jd: float) -> tuple[Rashi, float, bool]:
        p = ephemeris.position(jd, graha, profile)
        return _sign_of(p.longitude), p.longitude, p.retrograde

    sign, lon, retro = at(start_jd)
    spans: list[SignSpan] = []
    begun, began_retro = start_jd, retro
    jd = start_jd
    while jd < end_jd:
        within = lon % 30
        step = max(_MIN_STEP, min(within, 30 - within) / top)
        nxt = min(jd + step, end_jd)
        new_sign, new_lon, _ = at(nxt)
        if new_sign is not sign:
            lo, hi = jd, nxt
            while hi - lo > _PRECISION:
                mid = (lo + hi) / 2
                if at(mid)[0] is sign:
                    lo = mid
                else:
                    hi = mid
            spans.append(SignSpan(graha=graha, sign=sign, start_jd=begun, end_jd=hi,
                                  retrograde_entry=began_retro))  # fmt: skip
            begun, began_retro = hi, at(hi)[2]
            sign = new_sign
        jd, lon = nxt, new_lon
    spans.append(SignSpan(graha=graha, sign=sign, start_jd=begun, end_jd=end_jd,
                          retrograde_entry=began_retro))  # fmt: skip
    return tuple(spans)


def _opposite(spans: tuple[SignSpan, ...], graha: Graha) -> tuple[SignSpan, ...]:
    return tuple(
        s.model_copy(update={"graha": graha, "sign": Rashi((int(s.sign) + 6) % 12)}) for s in spans
    )


def saturn_periods(saturn: tuple[SignSpan, ...], moon_sign: Rashi) -> tuple[SaturnPeriod, ...]:
    """Sade Sati, Kantaka and Ashtama Shani periods in Saturn's spans, in time order."""
    periods: list[SaturnPeriod] = []
    for kind in SaturnKind:
        runs: list[list[SignSpan]] = []
        for span in saturn:
            house = house_from(span.sign, moon_sign)
            if _KIND_OF_HOUSE.get(house) is not kind:
                continue
            if runs and span.start_jd - runs[-1][-1].end_jd < MERGE_GAP_DAYS:
                runs[-1].append(span)
            else:
                runs.append([span])
        for run in runs:
            phases = tuple(
                PhaseSpan(
                    phase=PHASE_OF_HOUSE.get(h := house_from(s.sign, moon_sign), Phase.SINGLE),
                    house_from_moon=h,
                    span=s,
                )
                for s in run
            )
            periods.append(SaturnPeriod(kind=kind, start_jd=run[0].start_jd,
                                        end_jd=run[-1].end_jd, phases=phases))  # fmt: skip
    return tuple(sorted(periods, key=lambda p: p.start_jd))


def build_transits(
    ephemeris: Ephemeris,
    profile: CalculationProfile,
    moon_sign: Rashi,
    start_jd: float,
    years: float = 100.0,
    *,
    fast_from_jd: float | None = None,
) -> Transits:
    end_jd = start_jd + years * YEAR_DAYS
    spans = {g: sign_spans(ephemeris, profile, g, start_jd, end_jd) for g in TRANSIT_GRAHAS}
    spans[Graha.KETU] = _opposite(spans[Graha.RAHU], Graha.KETU)
    return Transits(
        start_jd=start_jd,
        end_jd=end_jd,
        moon_sign=moon_sign,
        spans=spans,
        saturn_periods=saturn_periods(spans[Graha.SATURN], moon_sign),
        fast=(
            {
                g: sign_spans(ephemeris, profile, g, fast_from_jd, fast_from_jd + FAST_DAYS)
                for g in FAST_GRAHAS
            }
            if fast_from_jd is not None
            else {}
        ),
    )
