"""Draw D1, D9 and Chandra lagna charts (North and South Indian) for every golden chart.

Writes one HTML page per chart to ``out/charts/`` (git-ignored: private charts are real people).
Open the pages in a browser to compare with Jagannatha Hora. No network, no email.

    uv run python scripts/preview_charts.py [OUT_DIR]
"""

import html
import os
import sys
from pathlib import Path

from jyotish_engine.ephemeris.swiss import SwissEphemeris
from jyotish_engine.facts import BirthInput, build_chart_facts
from jyotish_engine.profile import load_profile
from jyotish_engine.testing.golden import load_golden_dir
from jyotish_server.charts import chart_data, north_indian_svg, south_indian_svg

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "engine" / "tests" / "golden"


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "charts"
    out.mkdir(parents=True, exist_ok=True)
    swiss = SwissEphemeris(Path(os.environ.get("JYOTISH_EPHE_PATH", ROOT / ".ephe")))
    charts = [c for d in (GOLDEN, GOLDEN / "private") if d.is_dir() for c in load_golden_dir(d)]
    for chart in charts:
        i = chart.input
        birth = BirthInput(
            local_date=i.date,
            local_time=i.time,
            latitude=i.latitude,
            longitude=i.longitude,
            utc_offset=i.utc_offset,
        )
        facts = build_chart_facts(birth, load_profile(chart.reference.profile), swiss)
        views = [
            chart_data(facts, 1, title="Rasi D1", degrees=True),
            chart_data(facts, 9, title="Navamsa D9"),
            chart_data(facts, 1, reference="Moon", title="Chandra Lagna"),
        ]
        rows = "".join(
            f"<tr><td>{north_indian_svg(v)}</td><td>{south_indian_svg(v)}</td></tr>" for v in views
        )
        page = (
            f"<!doctype html><meta charset='utf-8'><title>{html.escape(chart.id)}</title>"
            f"<h1>{html.escape(chart.id)}</h1><p>{i.date} {i.time} {i.place}</p>"
            f"<table><tr><th>North Indian</th><th>South Indian</th></tr>{rows}</table>"
        )
        target = out / f"{chart.id}.html"
        target.write_text(page, encoding="utf-8")
        for view in views[:1]:
            (out / f"{chart.id}-d1-north.svg").write_text(north_indian_svg(view), encoding="utf-8")
            (out / f"{chart.id}-d1-south.svg").write_text(south_indian_svg(view), encoding="utf-8")
        print(target)


if __name__ == "__main__":
    main()
