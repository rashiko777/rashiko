"""Render any product's PDF for the fictional sample people (never a real person's details).

For checking a design and for the sample on the website (``web/public/samples``). No database, no
network, and **never sends email** (ADR-0012).

    uv run python scripts/render_sample.py janma-kundli kundli-milan [--out DIR] [--style north]
"""

import argparse
import datetime as dt
import os
from pathlib import Path

from jyotish_engine.domain import Graha
from jyotish_engine.ephemeris.swiss import SwissEphemeris
from jyotish_engine.facts import BirthInput, ChartFacts, build_chart_facts
from jyotish_engine.profile import load_profile
from jyotish_interpret.chart import ChartView
from jyotish_interpret.findings import find
from jyotish_interpret.rules import default_rule_set
from jyotish_server.orders import load_catalog
from jyotish_server.reports import (
    ChartStyleChoice,
    ReportSubject,
    WeasyPrintRenderer,
    brihat_config,
    build_life_context,
    build_milan_context,
    focused_configs,
    kundli_config,
    render_life_html,
    render_milan_html,
)

ROOT = Path(__file__).resolve().parents[1]
IST = "Asia/Kolkata"
ANANYA = (
    ReportSubject(name="Ananya Rao", place="Mumbai, Maharashtra, India"),
    BirthInput(
        local_date=dt.date(1990, 3, 15),
        local_time=dt.time(6, 42),
        latitude=19.07283,
        longitude=72.88261,
        timezone=IST,
    ),
)
ROHAN = (
    ReportSubject(name="Rohan Mehta", place="Jaipur, Rajasthan, India"),
    BirthInput(
        local_date=dt.date(1988, 8, 21),
        local_time=dt.time(14, 20),
        latitude=26.91962,
        longitude=75.78781,
        timezone=IST,
    ),
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("products", nargs="+")
    parser.add_argument("--out", type=Path, default=ROOT / "out" / "samples")
    parser.add_argument("--style", choices=[s.value for s in ChartStyleChoice], default="north")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    swiss = SwissEphemeris(Path(os.environ.get("JYOTISH_EPHE_PATH", ROOT / ".ephe")))
    profile = load_profile("jh-default")
    rules = default_rule_set()
    catalog = load_catalog()
    renderer = WeasyPrintRenderer()
    style = ChartStyleChoice(args.style)
    now = dt.datetime.now(dt.UTC)

    def facts_of(birth: BirthInput) -> ChartFacts:
        return build_chart_facts(
            birth, profile, swiss, as_of=now, with_transits=True, varshaphal_years=10
        )

    subject, birth = ANANYA
    facts = facts_of(birth)
    moon = facts.planet_table.planets[Graha.MOON]
    print(
        f"{subject.name}: Lagna {facts.planet_table.lagna.rashi.english}, Moon "
        f"{moon.rashi.english}, {moon.nakshatra.english} pada {moon.pada}"
    )
    findings = find(rules, ChartView.from_facts(facts))
    for product_id in args.products:
        product = catalog.get(product_id)
        if product is None:
            raise SystemExit(f"no product {product_id}")
        if product.report == "kundli-milan":
            other, other_birth = ROHAN
            other_facts = facts_of(other_birth)
            html = render_milan_html(
                build_milan_context(
                    (other, other_facts, find(rules, ChartView.from_facts(other_facts))),
                    (subject, facts, findings),
                    kundli_config(),
                    chart_style=style,
                    generated_at=now,
                )
            )
        else:
            focus = focused_configs().get(product.report or "")
            config = (
                focus.kundli_config()
                if focus
                else brihat_config() if product.report == "brihat-kundli" else kundli_config()
            )  # fmt: skip
            html = render_life_html(
                build_life_context(
                    facts,
                    subject,
                    findings,
                    config,
                    chart_style=style,
                    generated_at=now,
                    title=product.name,
                    period_texts=rules.texts,
                    focus=focus,
                )
            )
        target = args.out / f"{product_id}.pdf"
        target.write_bytes(renderer.render(html))
        print(f"{target}  ({target.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
