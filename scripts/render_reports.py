"""Render the Kundli and Life Report PDFs for every golden chart into ``out/reports/``.

For review and bulk testing. **Never sends email** (ADR-0012). No network.

    uv run python scripts/render_reports.py [--style north|south|both] [OUT_DIR]
"""

import argparse
import datetime as dt
import os
import time
from pathlib import Path

from jyotish_engine.ephemeris.swiss import SwissEphemeris
from jyotish_engine.facts import BirthInput, build_chart_facts
from jyotish_engine.profile import load_profile
from jyotish_engine.testing.golden import load_golden_dir
from jyotish_interpret.chart import ChartView
from jyotish_interpret.findings import find
from jyotish_interpret.rules import default_rule_set
from jyotish_server.reports import (
    ChartStyleChoice,
    ReportSubject,
    WeasyPrintRenderer,
    brihat_config,
    build_kundli_context,
    build_life_context,
    kundli_config,
    render_kundli_html,
    render_life_html,
)

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "engine" / "tests" / "golden"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", nargs="?", type=Path, default=ROOT / "out" / "reports")
    parser.add_argument("--style", choices=[s.value for s in ChartStyleChoice], default="both")
    parser.add_argument(
        "--report", choices=["kundli", "life", "brihat", "both", "all"], default="all"
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    swiss = SwissEphemeris(Path(os.environ.get("JYOTISH_EPHE_PATH", ROOT / ".ephe")))
    renderer = WeasyPrintRenderer()
    config = kundli_config()
    rules = default_rule_set()
    now = dt.datetime.now(dt.UTC)
    charts = [c for d in (GOLDEN, GOLDEN / "private") if d.is_dir() for c in load_golden_dir(d)]
    for chart in charts:
        started = time.perf_counter()
        i = chart.input
        birth = BirthInput(
            local_date=i.date,
            local_time=i.time,
            latitude=i.latitude,
            longitude=i.longitude,
            utc_offset=i.utc_offset,
        )
        facts = build_chart_facts(
            birth,
            load_profile(chart.reference.profile),
            swiss,
            as_of=now,
            with_transits=True,
            varshaphal_years=5,
        )
        subject = ReportSubject(name=f"Golden chart {chart.id}", place=i.place)
        style = ChartStyleChoice(args.style)
        if args.report in ("kundli", "both", "all"):
            context = build_kundli_context(
                facts, subject, config, chart_style=style, generated_at=now
            )
            target = args.out / f"{chart.id}-kundli.pdf"
            target.write_bytes(renderer.render(render_kundli_html(context)))
            print(f"{target}  ({(time.perf_counter() - started) * 1000:.0f} ms)")
        if args.report in ("life", "both", "all"):
            findings = find(rules, ChartView.from_facts(facts))
            life = build_life_context(
                facts, subject, findings, config, chart_style=style, generated_at=now
            )
            target = args.out / f"{chart.id}-life.pdf"
            target.write_bytes(renderer.render(render_life_html(life)))
            print(
                f"{target}  ({len(findings.findings)} readings, rules {findings.rule_set_version})"
            )
        if args.report in ("brihat", "all"):
            findings = find(rules, ChartView.from_facts(facts))
            brihat = build_life_context(
                facts, subject, findings, brihat_config(), chart_style=style,
                generated_at=now, title="Brihat Kundli",
            )  # fmt: skip
            target = args.out / f"{chart.id}-brihat.pdf"
            pdf = renderer.render(render_life_html(brihat))
            target.write_bytes(pdf)
            print(f"{target}  ({len(pdf) // 1024} KB)")


if __name__ == "__main__":
    main()
