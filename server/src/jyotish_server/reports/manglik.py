"""The Mangal dosha (Manglik) check: a clear yes or no with the working, near the front of every
Kundali. It follows the definition of the ``mangal-dosha`` rule (the tests check they agree) and
names the variants other traditions use, so a different answer elsewhere can be understood."""

from pydantic import BaseModel, ConfigDict

from jyotish_engine.dignity import Dignity
from jyotish_engine.domain import Graha
from jyotish_interpret.chart import ChartView

HOUSES = (1, 2, 4, 7, 8, 12)
CANCELLING = {Dignity.OWN: "in its own sign", Dignity.MOOLATRIKONA: "in its moolatrikona sign",
              Dignity.EXALTED: "exalted"}  # fmt: skip
DEFINITION = (
    "Definition used: Mars in the 1st, 2nd, 4th, 7th, 8th or 12th house counted from the Lagna or "
    "from the Moon, unless Mars is in its own sign, its moolatrikona sign or exalted. Traditions "
    "differ: some leave out the 2nd house, some also count from Venus, and many list further "
    "cancellations, so another astrologer or website may answer differently. In marriage matching "
    "both charts are always compared; a similar placement in the partner's chart is held to "
    "balance it."
)


class ManglikCheck(BaseModel):
    model_config = ConfigDict(frozen=True)

    present: bool
    verdict: str
    rows: tuple[tuple[str, str], ...]
    definition: str = DEFINITION


def _ordinal(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def _from(view: ChartView, point: str) -> tuple[bool, str]:
    house = view.house_of(Graha.MARS.value, counted_from=point)
    counts = house in HOUSES
    return counts, f"{_ordinal(house)} house: {'counts' if counts else 'not one of the houses'}"


def manglik_check(view: ChartView, *, lagna_known: bool = True) -> ManglikCheck:
    """Without the birth time only the Moon can be counted from; the verdict says so."""
    from_lagna, lagna_text = _from(view, "Lagna")
    if not lagna_known:
        from_lagna, lagna_text = False, "not known without the birth time"
    from_moon, moon_text = _from(view, Graha.MOON.value)
    venus_house = view.house_of(Graha.MARS.value, counted_from=Graha.VENUS.value)
    dignity = view.dignity_of(Graha.MARS)
    cancelled = dignity in CANCELLING
    sign = view.bodies[Graha.MARS].sign.english
    placed = from_lagna or from_moon
    present = placed and not cancelled
    if present and not lagna_known:
        verdict = "Yes: Manglik counted from the Moon (the Lagna needs the birth time)"
    elif present:
        verdict = "Yes: Manglik by the definition used"
    elif placed:
        verdict = "No: Mars is placed for it, but the condition is cancelled"
    elif not lagna_known:
        verdict = "Not from the Moon; from the Lagna it cannot be checked without the birth time"
    else:
        verdict = "No: not Manglik"
    rows = (
        ("Mars", f"in {sign}"),
        ("From the Lagna", lagna_text),
        ("From the Moon", moon_text),
        ("From Venus (some traditions)", f"{_ordinal(venus_house)} house: not counted here"),
        (
            "Cancellation",
            f"Mars is {CANCELLING[dignity]}: cancels it" if dignity in CANCELLING else "none",
        ),
        ("Result", verdict),
    )
    return ManglikCheck(present=present, verdict=verdict, rows=rows)
