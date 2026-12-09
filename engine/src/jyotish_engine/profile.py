"""Calculation profiles: astrological method choices that legitimately vary between traditions.

A profile is a YAML file in ``jyotish_engine/profiles/<id>.yaml``. Nothing that varies between
schools or software is hardcoded in calculators; it is read from the profile. Fields are added as
the calculators that need them are built (see docs/architecture.md §4.4).
"""

import re
from enum import StrEnum
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from jyotish_engine.domain import VARGA_DIVISIONS

PROFILES_DIR = Path(__file__).parent / "profiles"
_PROFILE_ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class ProfileError(ValueError):
    """A profile is missing or invalid."""


class Ayanamsa(StrEnum):
    """Offset between tropical and sidereal zodiacs."""

    LAHIRI = "lahiri"
    """Lahiri as standardised by the Indian Calendar Reform Committee (fixed epoch value)."""
    TRUE_CHITRAPAKSHA = "true_chitrapaksha"
    """Spica (Chitra) kept at exactly 180° sidereal. Jagannatha Hora's default."""
    RAMAN = "raman"
    KRISHNAMURTI = "krishnamurti"
    YUKTESHWAR = "yukteshwar"


class NodeType(StrEnum):
    """How Rahu/Ketu are computed."""

    MEAN = "mean"
    TRUE = "true"


class PositionType(StrEnum):
    """Which physical corrections are applied to planet positions."""

    TRUE = "true"
    """Geometric positions: no light-time, aberration or nutation (Jagannatha Hora)."""
    APPARENT = "apparent"
    """Where the body appears from Earth: light-time, aberration, deflection, nutation applied."""


class SunriseDefinition(StrEnum):
    """When the Sun counts as risen. Moves sunrise by several minutes; the Vedic day starts then."""

    HINDU = "hindu"
    """Centre of the Sun's disc on the horizon, no atmospheric refraction (traditional)."""
    DISC_CENTRE_REFRACTION = "disc_centre_refraction"
    UPPER_LIMB_REFRACTION = "upper_limb_refraction"
    """Top edge visible with refraction — the civil/Western definition."""


class DashaYear(StrEnum):
    """How long one dasha year is."""

    SOLAR = "solar"
    """One sidereal revolution of the true Sun; fractions follow the Sun's actual motion
    (Jagannatha Hora, measured)."""
    SIDEREAL = "sidereal"
    """Fixed 365.256363 days."""
    TROPICAL = "tropical"
    """Fixed 365.24219 days."""
    JULIAN = "julian"
    """Fixed 365.25 days."""
    SAVANA = "savana"
    """Fixed 360 days."""


class BhavaSystem(StrEnum):
    """How the bhava (house) chart divides the zodiac. The rasi chart always uses whole signs."""

    EQUAL = "equal"
    """Twelve 30° houses with the Lagna degree in the middle of the 1st."""
    SRIPATI = "sripati"
    """House middles at the Lagna, midheaven and their opposites, the quadrants between them
    trisected; each house starts halfway between two middles."""


class VargaMethod(StrEnum):
    """How a divisional chart maps a longitude to a sign."""

    PARASHARA = "parashara"
    """Brihat Parashara Hora Shastra's rule for that division (the default)."""
    CYCLIC = "cyclic"
    """Parivritti: divisions counted continuously from Aries through the zodiac."""
    UMA_SHAMBHU_HORA = "uma_shambhu_hora"
    """D2 only: odd signs -> 2s, 2s+1; even signs -> 2s+1, 2s.

    Jagannatha Hora "Re-interpreted Parasara Hora (Uma-Shambhu)", printed "D-2 (US)".
    """


class CalculationProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    description: str
    ayanamsa: Ayanamsa
    node_type: NodeType
    position_type: PositionType
    sunrise: SunriseDefinition
    dasha_year: DashaYear
    bhava_system: BhavaSystem
    varga_methods: dict[int, VargaMethod] = Field(default_factory=dict)
    """Per-division overrides; divisions not listed use :attr:`VargaMethod.PARASHARA`."""

    @field_validator("varga_methods")
    @classmethod
    def _known_divisions(cls, value: dict[int, VargaMethod]) -> dict[int, VargaMethod]:
        unknown = sorted(set(value) - set(VARGA_DIVISIONS))
        if unknown:
            raise ValueError(f"unsupported divisions {unknown}; supported: {VARGA_DIVISIONS}")
        return value

    def varga_method(self, division: int) -> VargaMethod:
        return self.varga_methods.get(division, VargaMethod.PARASHARA)


def load_profile(profile_id: str, *, directory: Path = PROFILES_DIR) -> CalculationProfile:
    """Load ``<directory>/<profile_id>.yaml``. Raises :class:`ProfileError` on any problem."""
    if not _PROFILE_ID.match(profile_id):
        raise ProfileError(f"Invalid profile id: {profile_id!r}")
    path = directory / f"{profile_id}.yaml"
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ProfileError(f"Profile not found: {profile_id!r}") from exc
    except yaml.YAMLError as exc:
        raise ProfileError(f"{path.name}: invalid YAML: {exc}") from exc

    try:
        profile = CalculationProfile.model_validate(data)
    except ValidationError as exc:
        raise ProfileError(f"{path.name}: {exc}") from exc
    if profile.id != profile_id:
        raise ProfileError(f"{path.name}: id {profile.id!r} does not match file name")
    return profile
