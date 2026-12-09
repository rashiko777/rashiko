"""Download the pinned Swiss Ephemeris data files and verify their SHA-256 checksums.

Used by developers (`make ephe`), CI and Docker so every environment computes with identical data.
Files cover 1800-01-01 .. 2399-12-31. Source: the official Swiss Ephemeris repository, pinned to a
commit. Changing the commit or files is a deliberate, reviewed change (re-run golden tests).

Usage: python scripts/fetch_ephemeris.py [target_dir]   (default: .ephe)
"""

import hashlib
import sys
import urllib.request
from pathlib import Path

COMMIT = "79d3553f5e7ecfaf4fab0862d5d7859421b8cd01"
BASE_URL = f"https://raw.githubusercontent.com/aloistr/swisseph/{COMMIT}/ephe/"
FILES = {
    "sepl_18.se1": "9f057b316b1890a7f9340d0bf92db96edbab4939dbcc54762b62f6a70a059eb0",  # planets
    "semo_18.se1": "1ca07bd67c24374d77226180c20a4f9996cba013697894810518e7eb582ca4f7",  # moon
    "seas_18.se1": "911a60ed2d706049dab426c03ebc58978fbef20ffd22f9ad957daa2a721e7d89",  # asteroids
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    target = Path(sys.argv[1] if len(sys.argv) > 1 else ".ephe")
    target.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        path = target / name
        if path.is_file() and sha256(path) == expected:
            print(f"ok       {path}")
            continue
        tmp = path.with_suffix(".part")
        with urllib.request.urlopen(BASE_URL + name, timeout=60) as response:
            tmp.write_bytes(response.read())
        actual = sha256(tmp)
        if actual != expected:
            tmp.unlink()
            print(f"CHECKSUM MISMATCH {name}: expected {expected}, got {actual}", file=sys.stderr)
            return 1
        tmp.replace(path)
        print(f"fetched  {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
