"""The approximate city and country of a visitor, for the analytics dashboard.

Looked up from the IP address in DB-IP's "IP to City Lite" database (CC BY 4.0,
https://db-ip.com), a file on our own server: the address is not sent anywhere and is never
stored; only the city, country and the city's map position are kept with the event (see the
privacy policy). Without the file (development, tests) nothing is looked up.
"""

import ipaddress
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import maxminddb
import structlog

log = structlog.get_logger()


@dataclass(frozen=True)
class GeoPlace:
    city: str | None
    country_code: str | None
    """ISO 3166 alpha-2, e.g. "IN"."""
    latitude: float | None
    """Of the city, rounded to a tenth of a degree (about 11 km)."""
    longitude: float | None


def _public(ip: str) -> bool:
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return address.is_global


@cache
def _reader(path: str) -> Any:
    try:
        return maxminddb.open_database(path)
    except (OSError, ValueError) as e:  # missing or damaged: run without cities
        log.warning("geoip_unavailable", path=path, error=str(e))
        return None


def locate(ip: str | None, path: Path | None) -> GeoPlace | None:
    """The place of a public IP address, if the database knows it."""
    if not ip or path is None or not _public(ip):
        return None
    reader = _reader(str(path))
    if reader is None:
        return None
    try:
        found = reader.get(ip)
    except ValueError:
        return None
    if not isinstance(found, dict):
        return None
    city = (found.get("city") or {}).get("names", {}).get("en")
    country = (found.get("country") or {}).get("iso_code")
    where = found.get("location") or {}
    lat, lon = where.get("latitude"), where.get("longitude")
    return GeoPlace(
        city=str(city)[:80] if city else None,
        country_code=str(country)[:2] if country else None,
        latitude=round(float(lat), 1) if lat is not None else None,
        longitude=round(float(lon), 1) if lon is not None else None,
    )
