"""Import GeoNames places into Postgres and search them by name prefix."""

import io
import math
from collections.abc import Iterable

from pydantic import BaseModel, ConfigDict
from sqlalchemy import Connection, text

from jyotish_engine.chrono import UnknownTimezoneError, load_zone
from jyotish_server.geo.geonames import PlaceRecord
from jyotish_server.geo.normalize import normalise_place

MIN_QUERY_LENGTH = 2
MAX_RESULTS = 25


class PlaceResult(BaseModel):
    """What the order form shows and stores for a chosen birth place."""

    model_config = ConfigDict(frozen=True)

    geonames_id: int
    label: str
    country_code: str
    latitude: float
    longitude: float
    timezone: str
    population: int


class ImportReport(BaseModel):
    places: int
    names: int
    skipped_unknown_timezone: int


def _copy(conn: Connection, table: str, columns: str, rows: Iterable[tuple[object, ...]]) -> int:
    buffer = io.StringIO()
    count = 0
    for row in rows:
        buffer.write("\t".join(str(v).replace("\t", " ").replace("\n", " ") for v in row) + "\n")
        count += 1
    buffer.seek(0)
    raw = conn.connection.driver_connection
    assert raw is not None
    with raw.cursor() as cursor, cursor.copy(f"COPY {table} ({columns}) FROM STDIN") as copy:
        while chunk := buffer.read(1 << 20):
            copy.write(chunk)
    return count


def import_places(conn: Connection, records: Iterable[PlaceRecord]) -> ImportReport:
    """Replace all places with ``records`` (one transaction: searches never see a half import).

    Places whose time zone is unknown to the engine's pinned tz database are skipped, because a
    birth there could not be converted to UTC.
    """
    places: list[tuple[object, ...]] = []
    names: list[tuple[object, ...]] = []
    skipped = 0
    known_zones: dict[str, bool] = {}
    for r in records:
        if r.timezone not in known_zones:
            try:
                load_zone(r.timezone)
                known_zones[r.timezone] = True
            except UnknownTimezoneError:
                known_zones[r.timezone] = False
        if not known_zones[r.timezone]:
            skipped += 1
            continue
        places.append(
            (
                r.geonames_id,
                r.name,
                r.label,
                r.country_code,
                r.latitude,
                r.longitude,
                r.timezone,
                r.population,
            )
        )
        names.extend((r.geonames_id, n, "t") for n in r.primary_names)
        names.extend((r.geonames_id, n, "f") for n in r.other_names)

    conn.execute(text("TRUNCATE place_names, places"))
    n_places = _copy(
        conn,
        "places",
        "geonames_id, name, label, country_code, latitude, longitude, timezone, population",
        places,
    )
    n_names = _copy(conn, "place_names", "place_id, name_norm, is_primary", names)
    conn.execute(text("ANALYZE places; ANALYZE place_names"))
    return ImportReport(places=n_places, names=n_names, skipped_unknown_timezone=skipped)


_SEARCH = text(
    """
    SELECT p.geonames_id, p.label, p.country_code, p.latitude, p.longitude, p.timezone,
           p.population
    FROM place_names n JOIN places p ON p.geonames_id = n.place_id
    WHERE n.name_norm LIKE :prefix
      AND (CAST(:country AS text) IS NULL OR p.country_code = :country)
    GROUP BY p.geonames_id
    ORDER BY bool_or(n.name_norm = :query) DESC,      -- exact name first
             (p.country_code = :prefer) DESC,          -- then the customer's likely country
             bool_or(n.is_primary) DESC,               -- official names before old/alternate ones
             p.population DESC, p.geonames_id
    LIMIT :limit
    """
)


def search_places(
    conn: Connection,
    query: str,
    *,
    country: str | None = None,
    prefer_country: str | None = None,
    limit: int = 10,
) -> list[PlaceResult]:
    """Places whose name starts with ``query`` (any case/accents), best matches first.

    ``country`` restricts results to one country; ``prefer_country`` only ranks it first among
    equally good matches (e.g. "Madras" -> Chennai, India before Madras, Oregon).
    """
    norm = normalise_place(query)
    if len(norm) < MIN_QUERY_LENGTH:
        return []
    rows = conn.execute(
        _SEARCH,
        {
            "prefix": norm + "%",  # normalisation leaves only [a-z0-9 ]: no LIKE wildcards
            "query": norm,
            "country": country.upper() if country else None,
            "prefer": prefer_country.upper() if prefer_country else "",
            "limit": max(1, min(limit, MAX_RESULTS)),
        },
    )
    return [PlaceResult.model_validate(row._mapping) for row in rows]


# Each tenfold of population counts as this much nearer (degrees of latitude, about 4.4 km):
# someone in a city's neighbourhood sees the city's name, someone in a village near a town the
# town's (the panchang is the same within a few kilometres; a known name is easier to recognise).
SIZE_BONUS = 0.04
_NEAREST = text(
    """
    SELECT geonames_id, label, country_code, latitude, longitude, timezone, population
    FROM places
    WHERE latitude BETWEEN :lat - :span AND :lat + :span
      AND longitude BETWEEN :lon - :lon_span AND :lon + :lon_span
    ORDER BY sqrt(power(latitude - :lat, 2) + power((longitude - :lon) * :cos_lat, 2))
               - :bonus * log(population + 1),
             geonames_id
    LIMIT 1
    """
)


def nearest_place(conn: Connection, latitude: float, longitude: float) -> PlaceResult | None:
    """The town for a position, within about 60 km: the nearest, with larger towns favoured."""
    span = 0.55  # degrees of latitude, about 60 km
    cos_lat = max(math.cos(math.radians(latitude)), 0.05)
    row = conn.execute(
        _NEAREST,
        {
            "lat": latitude,
            "lon": longitude,
            "span": span,
            "lon_span": span / cos_lat,
            "cos_lat": cos_lat,
            "bonus": SIZE_BONUS,
        },
    ).first()
    return PlaceResult.model_validate(row._mapping) if row else None
