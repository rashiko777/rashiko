"""Read the GeoNames dumps (cities, first-level divisions, countries) into place records.

Files (tab-separated, UTF-8) from https://download.geonames.org/export/dump/ — data © GeoNames,
CC BY 4.0 (attribution required wherever the data is shown).
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from jyotish_server.geo.normalize import normalise_place

_SEARCHABLE_ALIAS = re.compile(r"^[a-z][a-z ]{3,}$")


@dataclass(frozen=True)
class PlaceRecord:
    geonames_id: int
    name: str
    admin1: str | None
    country_code: str
    country: str
    latitude: float
    longitude: float
    timezone: str
    population: int
    primary_names: frozenset[str]
    """Normalised official and ASCII names."""
    other_names: frozenset[str]
    """Normalised alternate names worth searching (e.g. "bombay"), excluding the primary ones."""

    @property
    def label(self) -> str:
        return ", ".join(part for part in (self.name, self.admin1, self.country) if part)


def _rows(path: Path) -> Iterator[list[str]]:
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("#") or not line.strip():
                continue
            yield line.rstrip("\n").split("\t")


def read_admin1(path: Path) -> dict[str, str]:
    """ "IN.16" -> "Maharashtra"."""
    return {row[0]: row[1] for row in _rows(path)}


def read_countries(path: Path) -> dict[str, str]:
    """ "IN" -> "India"."""
    return {row[0]: row[4] for row in _rows(path)}


def _aliases(raw: str, primary: frozenset[str]) -> frozenset[str]:
    names = set()
    for alias in filter(None, raw.split(",")):
        if alias.isupper():  # codes such as BOM, CCU
            continue
        norm = normalise_place(alias)
        if _SEARCHABLE_ALIAS.match(norm) and norm not in primary:
            names.add(norm)
    return frozenset(names)


def read_cities(
    path: Path, admin1: dict[str, str], countries: dict[str, str]
) -> Iterator[PlaceRecord]:
    for row in _rows(path):
        (geonames_id, name, ascii_name, alternates, lat, lon, _fclass, _fcode, cc, _cc2,
         admin1_code, *_admin234, population, _elev, _dem, timezone, _modified) = row  # fmt: skip
        primary = frozenset(n for n in (normalise_place(name), normalise_place(ascii_name)) if n)
        yield PlaceRecord(
            geonames_id=int(geonames_id),
            name=name,
            admin1=admin1.get(f"{cc}.{admin1_code}"),
            country_code=cc,
            country=countries.get(cc, cc),
            latitude=float(lat),
            longitude=float(lon),
            timezone=timezone,
            population=int(population or 0),
            primary_names=primary,
            other_names=_aliases(alternates, primary),
        )
