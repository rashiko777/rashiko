"""Import the repository's rule files into the database as a release and activate it (ADR-0014).

    uv run python scripts/import_rules.py [--no-activate] [--force]

Safe to run repeatedly: only rules whose file or text changed get a new version. Refuses when
published Rule Studio work is not in the files (run `make rules-export` first); --force
discards that work.
"""

import argparse
import datetime as dt

from sqlalchemy.orm import Session

from jyotish_server.db import make_engine
from jyotish_server.settings import DatabaseSettings
from jyotish_server.studio.store import ImportConflictError, import_seed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-activate", action="store_true")
    parser.add_argument(
        "--force", action="store_true", help="discard published Studio work not in the files"
    )
    args = parser.parse_args()
    engine = make_engine(DatabaseSettings().database_url.get_secret_value())
    with Session(engine) as session:
        try:
            release = import_seed(
                session,
                now=dt.datetime.now(dt.UTC),
                activate_release=not args.no_activate,
                force=args.force,
            )
        except ImportConflictError as exc:
            raise SystemExit(str(exc)) from None
        session.commit()
        state = "active" if release.is_active else "not activated"
        print(f"release {release.version} with {len(release.rules)} rules ({state})")


if __name__ == "__main__":
    main()
