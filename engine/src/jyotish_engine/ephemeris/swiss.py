"""Swiss Ephemeris adapter (pyswisseph). The ONLY module that imports ``swisseph`` (ADR-0003).

Precision guard: when its data files are missing or do not cover a date, Swiss Ephemeris silently
falls back to the lower-precision built-in Moshier theory. This adapter checks the returned flags on
every call and raises :class:`EphemerisDataError` instead of returning a less accurate answer.

Method (validated against Jagannatha Hora to 0.01", see profiles/jh-default.yaml):

* planets: sidereal ecliptic positions, with ``FLG_TRUEPOS | FLG_NONUT`` for
  :attr:`PositionType.TRUE` profiles;
* ayanamsa: computed with the same flags as the planets;
* ascendant: tropical ascendant minus that ayanamsa.

pyswisseph keeps global state (ephemeris path, sidereal mode), so every call holds a module lock.
The C library also reads the ``SE_EPHE_PATH`` environment variable, which silently overrides the
configured path; the adapter refuses to start while it is set.
"""

import os
import threading
from pathlib import Path
from typing import Final

import swisseph as swe

from jyotish_engine.domain import Graha, WesternBody, normalize_degrees
from jyotish_engine.ephemeris import Angles, BodyPosition
from jyotish_engine.profile import (
    Ayanamsa,
    CalculationProfile,
    NodeType,
    PositionType,
    SunriseDefinition,
)

_LOCK = threading.Lock()
# Swiss Ephemeris keeps its settings per thread on Linux (thread-local storage), so remember
# per thread which path was set; a process-wide flag left new threads without data files.
_thread_state = threading.local()

_SIDEREAL_MODE: Final[dict[Ayanamsa, int]] = {
    Ayanamsa.LAHIRI: swe.SIDM_LAHIRI,
    Ayanamsa.TRUE_CHITRAPAKSHA: swe.SIDM_TRUE_CITRA,
    Ayanamsa.RAMAN: swe.SIDM_RAMAN,
    Ayanamsa.KRISHNAMURTI: swe.SIDM_KRISHNAMURTI,
    Ayanamsa.YUKTESHWAR: swe.SIDM_YUKTESHWAR,
}
_NODE_BODY: Final[dict[NodeType, int]] = {
    NodeType.MEAN: swe.MEAN_NODE,
    NodeType.TRUE: swe.TRUE_NODE,
}
_PLANET_BODY: Final[dict[Graha, int]] = {
    Graha.SUN: swe.SUN,
    Graha.MOON: swe.MOON,
    Graha.MARS: swe.MARS,
    Graha.MERCURY: swe.MERCURY,
    Graha.JUPITER: swe.JUPITER,
    Graha.VENUS: swe.VENUS,
    Graha.SATURN: swe.SATURN,
}
_WESTERN_BODY: Final[dict[WesternBody, int]] = {
    WesternBody.SUN: swe.SUN,
    WesternBody.MOON: swe.MOON,
    WesternBody.MERCURY: swe.MERCURY,
    WesternBody.VENUS: swe.VENUS,
    WesternBody.MARS: swe.MARS,
    WesternBody.JUPITER: swe.JUPITER,
    WesternBody.SATURN: swe.SATURN,
    WesternBody.URANUS: swe.URANUS,
    WesternBody.NEPTUNE: swe.NEPTUNE,
    WesternBody.PLUTO: swe.PLUTO,
}
_POSITION_FLAGS: Final[dict[PositionType, int]] = {
    PositionType.TRUE: swe.FLG_TRUEPOS | swe.FLG_NONUT,
    PositionType.APPARENT: 0,
}
_SUNRISE_FLAGS: Final[dict[SunriseDefinition, int]] = {
    SunriseDefinition.HINDU: swe.BIT_DISC_CENTER | swe.BIT_NO_REFRACTION,
    SunriseDefinition.DISC_CENTRE_REFRACTION: swe.BIT_DISC_CENTER,
    SunriseDefinition.UPPER_LIMB_REFRACTION: 0,
}
_HOUSE_SYSTEM_WHOLE_SIGN: Final = b"W"  # only the ascendant is used; works at any latitude < 90


class EphemerisDataError(RuntimeError):
    """Ephemeris data files are missing, unreadable, or do not cover the requested date."""


class NoSunriseError(ValueError):
    """The Sun does not rise or set within a day here (polar day or night)."""


class SwissEphemeris:
    """:class:`jyotish_engine.ephemeris.Ephemeris` implementation backed by Swiss Ephemeris."""

    def __init__(self, ephe_path: Path) -> None:
        if "SE_EPHE_PATH" in os.environ:
            raise EphemerisDataError(
                "Environment variable SE_EPHE_PATH is set. The Swiss Ephemeris C library would use "
                "it instead of the configured directory; unset it and use JYOTISH_EPHE_PATH."
            )
        if not ephe_path.is_dir():
            raise EphemerisDataError(f"Ephemeris directory not found: {ephe_path}")
        self._path = str(ephe_path.resolve())

    # ------------------------------------------------------------------ internals

    def _activate(self, profile: CalculationProfile) -> None:
        """Point pyswisseph at our files and sidereal mode. Caller must hold _LOCK."""
        if getattr(_thread_state, "path", None) != self._path:
            swe.set_ephe_path(self._path)
            _thread_state.path = self._path
        swe.set_sid_mode(_SIDEREAL_MODE[profile.ayanamsa])

    def _require_swiss_data(self, return_flags: int, what: str, jd_ut: float) -> None:
        if not return_flags & swe.FLG_SWIEPH:
            raise EphemerisDataError(
                f"No Swiss Ephemeris data file in {self._path} covers {what} at JD {jd_ut} "
                "(refusing low-precision fallback)"
            )

    def _calc(self, jd_ut: float, body: int, flags: int, what: str) -> tuple[float, ...]:
        try:
            values, return_flags = swe.calc_ut(jd_ut, body, flags)
        except swe.Error as exc:
            raise EphemerisDataError(f"Swiss Ephemeris failed for {what}: {exc}") from exc
        self._require_swiss_data(return_flags, what, jd_ut)
        return tuple(values)

    def _ayanamsa_locked(self, jd_ut: float, profile: CalculationProfile) -> float:
        flags = swe.FLG_SWIEPH | _POSITION_FLAGS[profile.position_type]
        try:
            return_flags, value = swe.get_ayanamsa_ex_ut(jd_ut, flags)
        except swe.Error as exc:
            raise EphemerisDataError(f"Swiss Ephemeris failed for ayanamsa: {exc}") from exc
        self._require_swiss_data(return_flags, "ayanamsa", jd_ut)
        return float(value)

    # ------------------------------------------------------------------ port API

    def _body_locked(self, jd_ut: float, graha: Graha, profile: CalculationProfile) -> BodyPosition:
        flags = (
            swe.FLG_SWIEPH
            | swe.FLG_SPEED
            | swe.FLG_SIDEREAL
            | _POSITION_FLAGS[profile.position_type]
        )
        if graha is Graha.KETU:
            rahu = self._body_locked(jd_ut, Graha.RAHU, profile)
            return BodyPosition(
                longitude=normalize_degrees(rahu.longitude + 180.0),
                latitude=-rahu.latitude,
                speed=rahu.speed,
                distance=rahu.distance,
            )
        body = _NODE_BODY[profile.node_type] if graha is Graha.RAHU else _PLANET_BODY[graha]
        lon, lat, dist, speed, *_ = self._calc(jd_ut, body, flags, graha.value)
        return BodyPosition(
            longitude=normalize_degrees(lon), latitude=lat, speed=speed, distance=dist
        )

    def positions(self, jd_ut: float, profile: CalculationProfile) -> dict[Graha, BodyPosition]:
        with _LOCK:
            self._activate(profile)
            return {graha: self._body_locked(jd_ut, graha, profile) for graha in Graha}

    def position(self, jd_ut: float, graha: Graha, profile: CalculationProfile) -> BodyPosition:
        with _LOCK:
            self._activate(profile)
            return self._body_locked(jd_ut, graha, profile)

    def tropical_positions(self, jd_ut: float) -> dict[WesternBody, BodyPosition]:
        """Western astrology's positions: tropical, apparent (aberration, light time, nutation),
        geocentric. No ayanamsa and no sidereal mode."""
        flags = swe.FLG_SWIEPH | swe.FLG_SPEED
        with _LOCK:
            if getattr(_thread_state, "path", None) != self._path:
                swe.set_ephe_path(self._path)
                _thread_state.path = self._path
            result = {}
            for body, number in _WESTERN_BODY.items():
                lon, lat, dist, speed, *_ = self._calc(jd_ut, number, flags, body.value)
                result[body] = BodyPosition(
                    longitude=normalize_degrees(lon), latitude=lat, speed=speed, distance=dist
                )
            return result

    def ayanamsa(self, jd_ut: float, profile: CalculationProfile) -> float:
        with _LOCK:
            self._activate(profile)
            return self._ayanamsa_locked(jd_ut, profile)

    def ascendant(
        self, jd_ut: float, latitude: float, longitude: float, profile: CalculationProfile
    ) -> float:
        return self.angles(jd_ut, latitude, longitude, profile).ascendant

    def angles(
        self, jd_ut: float, latitude: float, longitude: float, profile: CalculationProfile
    ) -> Angles:
        if not -90 < latitude < 90:
            raise ValueError(f"latitude must be strictly between -90 and 90, got {latitude}")
        if not -180 <= longitude <= 180:
            raise ValueError(f"longitude must be within ±180, got {longitude}")
        with _LOCK:
            self._activate(profile)
            try:
                _cusps, ascmc = swe.houses_ex(
                    jd_ut, latitude, longitude, _HOUSE_SYSTEM_WHOLE_SIGN, swe.FLG_SWIEPH
                )
            except swe.Error as exc:
                raise EphemerisDataError(f"Swiss Ephemeris failed for ascendant: {exc}") from exc
            ayanamsa = self._ayanamsa_locked(jd_ut, profile)
        return Angles(
            ascendant=normalize_degrees(ascmc[0] - ayanamsa),
            midheaven=normalize_degrees(ascmc[1] - ayanamsa),
        )

    def _rise_or_set(
        self,
        jd_ut: float,
        latitude: float,
        longitude: float,
        profile: CalculationProfile,
        event: int,
    ) -> float:
        if not -90 < latitude < 90:
            raise ValueError(f"latitude must be strictly between -90 and 90, got {latitude}")
        name = "sunrise" if event == swe.CALC_RISE else "sunset"
        with _LOCK:
            self._activate(profile)
            # Precision guard: rise_trans has no return flags, so verify data coverage directly.
            self._calc(jd_ut, swe.SUN, swe.FLG_SWIEPH, name)
            try:
                status, times = swe.rise_trans(
                    jd_ut,
                    swe.SUN,
                    event | _SUNRISE_FLAGS[profile.sunrise],
                    (longitude, latitude, 0.0),
                    0.0,
                    0.0,
                    swe.FLG_SWIEPH,
                )
            except swe.Error as exc:
                raise EphemerisDataError(f"Swiss Ephemeris failed for {name}: {exc}") from exc
        event_jd = float(times[0])
        # status -2: circumpolar. An event > 1.5 days away also means "none on this day".
        if status == -2 or event_jd - jd_ut > 1.5:
            raise NoSunriseError(f"No {name} within a day at latitude {latitude}")
        return event_jd

    def next_sunrise(
        self, jd_ut: float, latitude: float, longitude: float, profile: CalculationProfile
    ) -> float:
        return self._rise_or_set(jd_ut, latitude, longitude, profile, swe.CALC_RISE)

    def next_sunset(
        self, jd_ut: float, latitude: float, longitude: float, profile: CalculationProfile
    ) -> float:
        return self._rise_or_set(jd_ut, latitude, longitude, profile, swe.CALC_SET)
