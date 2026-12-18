"""Write the reference tables the website's explainer pages show (the nakshatras, the tithis,
the Rahu Kaal order, the kootas of marriage matching), from the engine's own data, so the pages
and the calculations agree.

    uv run python scripts/export_reference.py web/src/lib/reference.json
"""

import json
import sys
from pathlib import Path

from jyotish_engine.ashtakoota import MAXIMUM, ashtakoota_table
from jyotish_engine.nakshatra import Nakshatra
from jyotish_engine.panchanga import tithi_of
from jyotish_server.reports.chart_readings import chart_readings
from jyotish_server.reports.milan import milan_config
from jyotish_server.tools.panchang import GULIKA, RAHU_KAAL, YAMAGANDA

WEEKDAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")
# The tithis fall in five groups that repeat three times a fortnight (Muhurta texts).
TITHI_GROUPS = ("Nanda", "Bhadra", "Jaya", "Rikta", "Purna")


def main() -> None:
    table = ashtakoota_table()
    readings = chart_readings().nakshatras
    nakshatras = []
    for n in Nakshatra:
        profile = readings[n.english]
        nakshatras.append(
            {
                "number": int(n) + 1,
                "name": n.english,
                "from": round(int(n) * 360 / 27, 4),
                "lord": n.lord.value,
                "deity": profile.deity,
                "symbol": profile.symbol,
                "nature": profile.nature,
                "gana": table.gana.nakshatras[int(n)],
                "nadi": table.nadi.nakshatras[int(n)],
                "yoni": table.yoni.nakshatras[int(n)],
            }
        )
    tithis = []
    for i in range(30):
        t = tithi_of(0.0, i * 12 + 6)
        tithis.append(
            {
                "number": t.number,
                "paksha": t.paksha.value,
                "name": t.name,
                "group": TITHI_GROUPS[i % 5],
            }
        )
    milan = milan_config()
    reference = {
        "kootas": [
            {"name": name, "maximum": MAXIMUM[name], "about": milan.kootas[name].about}
            for name in MAXIMUM
        ],
        "milan_bands": [{"from": b.start, "label": b.label, "text": b.text} for b in milan.bands],
        "nadi_dosha": milan.nadi_dosha,
        "bhakoot_dosha": milan.bhakoot_dosha,
        "nakshatras": nakshatras,
        "tithis": tithis,
        "daytime_eighths": [
            {"weekday": d, "rahu_kaal": r, "yamaganda": y, "gulika": g}
            for d, r, y, g in zip(WEEKDAYS, RAHU_KAAL, YAMAGANDA, GULIKA, strict=True)
        ],
    }
    Path(sys.argv[1]).write_text(json.dumps(reference, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
