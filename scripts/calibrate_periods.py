"""Recompute the baseline and spreads of docs/specs/periodic-horoscope.md §3.

Reads every day from 2000 to 2059 for all twelve Moon signs (about half a minute) and prints the
mean daily score per area and the spread of the weekly, monthly and yearly means around it, for
``MU`` and ``SIGMA`` in ``jyotish_server/tools/horoscope/periodic.py``.

    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib uv run python scripts/calibrate_periods.py
"""

import datetime as dt
from pathlib import Path
from statistics import mean, pstdev

from jyotish_engine.domain import Rashi
from jyotish_engine.ephemeris.swiss import SwissEphemeris
from jyotish_engine.profile import load_profile
from jyotish_interpret.rules import default_rule_set
from jyotish_server.orders.catalog import load_catalog
from jyotish_server.tools.horoscope.common import AREAS
from jyotish_server.tools.horoscope.periodic import sky_days
from jyotish_server.tools.horoscope.vedic import read_sign

FIRST, LAST = dt.date(2000, 1, 3), dt.date(2059, 12, 28)  # Monday to Sunday


def main() -> None:
    ephemeris = SwissEphemeris(Path(".ephe"))
    profile = load_profile("jh-default")
    texts = default_rule_set().texts
    days = sky_days(FIRST, LAST, place=load_catalog().sky_place, ephemeris=ephemeris,
                    profile=profile)  # fmt: skip
    scores = {
        d.date: {r: [a.score for a in read_sign(r, d.positions, texts)[0]] for r in Rashi}
        for d in days
    }
    mu = [mean(v[r][a] for v in scores.values() for r in Rashi) for a in range(len(AREAS))]
    print("MU", {k: round(m, 4) for k, m in zip(AREAS, mu, strict=True)})

    def key(kind: str, d: dt.date) -> object:
        if kind == "weekly":
            return d - dt.timedelta(days=d.weekday())
        return (d.year, d.month) if kind == "monthly" else d.year

    for kind in ("weekly", "monthly", "yearly"):
        groups: dict[object, list[dt.date]] = {}
        for day in scores:
            groups.setdefault(key(kind, day), []).append(day)
        sigma = {
            area: round(
                pstdev(
                    mean(scores[d][r][a] for d in group) - mu[a]
                    for group in groups.values()
                    for r in Rashi
                ),
                4,
            )
            for a, area in enumerate(AREAS)
        }
        print(kind, sigma)


if __name__ == "__main__":
    main()
