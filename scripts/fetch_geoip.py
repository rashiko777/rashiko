"""Download DB-IP's free "IP to City Lite" database (CC BY 4.0) for the analytics dashboard.

    python scripts/fetch_geoip.py <folder> [YYYY-MM]

Writes <folder>/dbip-city-lite.mmdb. DB-IP publishes one file a month; if the month asked for is
not out yet, the month before is used. A failed download only warns: the site runs without cities.
"""

import datetime as dt
import gzip
import shutil
import sys
import urllib.request
from pathlib import Path

URL = "https://download.db-ip.com/free/dbip-city-lite-{month}.mmdb.gz"
HEADERS = {"User-Agent": "curl/8.7.1"}  # the download site refuses Python's default agent


def months(asked: str | None) -> list[str]:
    first = (
        dt.date.fromisoformat(f"{asked}-01")
        if asked
        else dt.datetime.now(dt.UTC).date().replace(day=1)
    )
    before = (first - dt.timedelta(days=1)).replace(day=1)
    return [first.strftime("%Y-%m"), before.strftime("%Y-%m")]


def main() -> int:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "dbip-city-lite.mmdb"
    for month in months(sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else None):
        try:
            request = urllib.request.Request(URL.format(month=month), headers=HEADERS)
            with (
                urllib.request.urlopen(request, timeout=120) as response,
                gzip.open(response) as data,
                open(target, "wb") as out,
            ):
                shutil.copyfileobj(data, out)
        except OSError as e:
            print(f"GeoIP {month}: {e}", file=sys.stderr)
            continue
        print(f"GeoIP: DB-IP City Lite {month}, {target.stat().st_size // 1_000_000} MB")
        return 0
    print("GeoIP: no database downloaded; the dashboard will show countries only.", file=sys.stderr)
    target.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
