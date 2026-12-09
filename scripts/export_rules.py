"""Write the active Rule Studio release back to the repository's rule and text files (ADR-0014).

    uv run python scripts/export_rules.py

Review the result with ``git diff`` and commit it: the files then match what reports use, and
CI tests the rules exactly as published in the Studio.
"""

from sqlalchemy.orm import Session

from jyotish_interpret.rules import load_rule_set
from jyotish_server.db import make_engine
from jyotish_server.settings import DatabaseSettings
from jyotish_server.studio.store import active_release, export_release


def main() -> None:
    engine = make_engine(DatabaseSettings().database_url.get_secret_value())
    with Session(engine) as session:
        release = active_release(session)
        if release is None:
            raise SystemExit("No active release: run make rules-import first.")
        written, removed = export_release(release)
    version = load_rule_set().version
    if version != release.version:
        raise SystemExit(f"Exported files load as {version}, not {release.version}: check git diff")
    print(f"release {release.version}: wrote {written} files, removed {removed}; files match")


if __name__ == "__main__":
    main()
