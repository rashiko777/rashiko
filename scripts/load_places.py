"""Download the GeoNames city dumps and import them into the database (DATABASE_URL).

    uv run python scripts/load_places.py [--data-dir .geonames] [--skip-download]

GeoNames publishes new dumps daily and has no versioned URLs, so instead of pinning, every run
records the SHA-256 and date of what it imported in ``<data-dir>/manifest.json``.
Data © GeoNames, CC BY 4.0 — attribution is required wherever place names are shown.
"""

import argparse
import datetime as dt
import hashlib
import json
import time
import urllib.request
import zipfile
from pathlib import Path

from jyotish_server.db import make_engine
from jyotish_server.geo import import_places, read_admin1, read_cities, read_countries
from jyotish_server.settings import DatabaseSettings

BASE_URL = "https://download.geonames.org/export/dump/"
FILES = ("cities1000.zip", "admin1CodesASCII.txt", "countryInfo.txt")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def download(data_dir: Path) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        print(f"downloading {name} …")
        urllib.request.urlretrieve(BASE_URL + name, data_dir / name)
    with zipfile.ZipFile(data_dir / "cities1000.zip") as archive:
        archive.extract("cities1000.txt", data_dir)
    manifest = {
        "source": BASE_URL,
        "licence": "CC BY 4.0, data © GeoNames (https://www.geonames.org)",
        "downloaded_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "sha256": {name: sha256(data_dir / name) for name in FILES},
    }
    (data_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path(".geonames"))
    parser.add_argument("--skip-download", action="store_true")
    args = parser.parse_args()
    if not args.skip_download:
        download(args.data_dir)
    started = time.perf_counter()
    records = read_cities(
        args.data_dir / "cities1000.txt",
        read_admin1(args.data_dir / "admin1CodesASCII.txt"),
        read_countries(args.data_dir / "countryInfo.txt"),
    )
    engine = make_engine(DatabaseSettings().database_url.get_secret_value())
    with engine.begin() as conn:
        report = import_places(conn, records)
    print(f"{report.model_dump()} in {time.perf_counter() - started:.1f} s")


if __name__ == "__main__":
    main()
