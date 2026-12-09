"""Planet table: the basic per-graha facts every report shows.

Pure function of ephemeris output — no I/O — so it is tested with hand-made positions and,
end-to-end, against Jagannatha Hora golden charts.
"""

from pydantic import BaseModel, ConfigDict

from jyotish_engine.domain import Graha, Rashi, deg_in_sign
from jyotish_engine.ephemeris import BodyPosition
from jyotish_engine.nakshatra import Nakshatra, nakshatra_position

_FROZEN = ConfigDict(frozen=True, extra="forbid")


class PointRow(BaseModel):
    """A sidereal point (Lagna or graha) split into sign and nakshatra terms."""

    model_config = _FROZEN

    longitude: float
    rashi: Rashi
    deg_in_sign: float
    nakshatra: Nakshatra
    pada: int
    nakshatra_lord: Graha
    nakshatra_fraction_left: float


class PlanetRow(PointRow):
    graha: Graha
    speed: float
    retrograde: bool
    house: int
    """Whole-sign house counted from the Lagna (1-12)."""


class PlanetTable(BaseModel):
    model_config = _FROZEN

    lagna: PointRow
    planets: dict[Graha, PlanetRow]


def _point_fields(longitude: float) -> dict[str, object]:
    nak = nakshatra_position(longitude)
    return {
        "longitude": longitude,
        "rashi": Rashi.of(longitude),
        "deg_in_sign": deg_in_sign(longitude),
        "nakshatra": nak.nakshatra,
        "pada": nak.pada,
        "nakshatra_lord": nak.nakshatra.lord,
        "nakshatra_fraction_left": nak.fraction_left,
    }


def whole_sign_house(longitude: float, ascendant: float) -> int:
    """House (1-12) of a longitude, counting whole signs from the Lagna's sign."""
    return (Rashi.of(longitude) - Rashi.of(ascendant)) % 12 + 1


def build_planet_table(positions: dict[Graha, BodyPosition], ascendant: float) -> PlanetTable:
    planets = {
        graha: PlanetRow.model_validate(
            _point_fields(positions[graha].longitude)
            | {
                "graha": graha,
                "speed": positions[graha].speed,
                "retrograde": positions[graha].retrograde,
                "house": whole_sign_house(positions[graha].longitude, ascendant),
            }
        )
        for graha in Graha
    }
    return PlanetTable(lagna=PointRow.model_validate(_point_fields(ascendant)), planets=planets)
