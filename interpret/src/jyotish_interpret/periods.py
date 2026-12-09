"""Dasha period readings: one per Vimshottari mahadasha and one per mahadasha-antardasha pair.

Each is a rule of kind ``period`` (``period-<lord>``, ``period-<maha>-<antar>``) whose condition
is ``always``: so the texts travel in rule releases and are edited in the Rule Studio like any
other. They never become findings. A report makes them specific to a chart by adding where the
period's lords stand and which houses they rule (classical texts read a period through them).
"""

from collections.abc import Mapping

from jyotish_engine.domain import Graha
from jyotish_interpret.rules import default_rule_set

HOUSE_THEMES: dict[int, str] = {
    1: "yourself, health and direction",
    2: "money, family and speech",
    3: "courage, siblings and communication",
    4: "home, your mother and property",
    5: "children, learning and creativity",
    6: "work, health and competition",
    7: "partnership and marriage",
    8: "change, research and shared resources",
    9: "fortune, teachers and your father",
    10: "career and public standing",
    11: "gains, friends and ambitions",
    12: "expenses, journeys abroad and spiritual life",
}
"""What each house brings forward when a period's lord occupies or rules it (plain words)."""


def period_texts(texts: Mapping[str, str] | None = None) -> dict[str, str]:
    """Every period text by key (``period-sun``, ``period-sun-moon``), from the given rule-set
    texts (the active release) or the repository's rules."""
    source = default_rule_set().texts if texts is None else texts
    return {k: v for k, v in source.items() if k.startswith("period-")}


def maha_text(lord: Graha, texts: Mapping[str, str] | None = None) -> str:
    return period_texts(texts)[f"period-{lord.value.lower()}"]


def antar_text(maha: Graha, antar: Graha, texts: Mapping[str, str] | None = None) -> str:
    return period_texts(texts)[f"period-{maha.value.lower()}-{antar.value.lower()}"]


TRANSIT_PLANETS = (Graha.SATURN, Graha.JUPITER, Graha.RAHU, Graha.KETU)


def transit_text(planet: Graha, house: int, texts: Mapping[str, str] | None = None) -> str:
    """The reading for ``planet`` transiting the ``house``-th sign from the natal Moon."""
    source = default_rule_set().texts if texts is None else texts
    return source[f"transit-{planet.value.lower()}-{house}"]
