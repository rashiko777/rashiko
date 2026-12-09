"""What goes in each sign of a chart, independent of how it is drawn."""

from pydantic import BaseModel, ConfigDict

from jyotish_engine.domain import Graha, Rashi, deg_in_sign
from jyotish_engine.facts import LAGNA, ChartFacts

ABBREVIATIONS: dict[str, str] = {
    LAGNA: "As",
    Graha.SUN: "Su",
    Graha.MOON: "Mo",
    Graha.MARS: "Ma",
    Graha.MERCURY: "Me",
    Graha.JUPITER: "Ju",
    Graha.VENUS: "Ve",
    Graha.SATURN: "Sa",
    Graha.RAHU: "Ra",
    Graha.KETU: "Ke",
}
"""Labels used in the drawings (the same two-letter forms as Jagannatha Hora)."""

RETROGRADE_MARK = "(R)"


class ChartData(BaseModel):
    """A chart ready to draw: the sign of house 1 and the labels standing in each sign."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    title: str
    first_house: Rashi
    cells: dict[Rashi, tuple[str, ...]]
    """Every sign, in zodiac order; empty signs have no labels."""

    def house_of(self, sign: Rashi) -> int:
        return (sign - self.first_house) % 12 + 1

    def sign_of_house(self, house: int) -> Rashi:
        return Rashi((self.first_house + house - 1) % 12)


def _label(body: str, facts: ChartFacts, *, degrees: bool) -> str:
    text = ABBREVIATIONS[body]
    if body != LAGNA:
        row = facts.planet_table.planets[Graha(body)]
        # The nodes always move backwards; marking them would add noise (JH does not either).
        if row.retrograde and Graha(body) not in (Graha.RAHU, Graha.KETU):
            text += RETROGRADE_MARK
    if degrees:
        longitude = (
            facts.angles.ascendant
            if body == LAGNA
            else facts.planet_table.planets[Graha(body)].longitude
        )
        text += f" {int(deg_in_sign(longitude))}°"
    return text


def chart_data(
    facts: ChartFacts,
    division: int = 1,
    *,
    reference: str = LAGNA,
    title: str | None = None,
    degrees: bool = False,
    show_lagna: bool = True,
) -> ChartData:
    """Chart of divisional chart D``division``, house 1 at ``reference``'s sign (Lagna or a graha).

    ``degrees`` adds whole degrees within the sign; only meaningful for D1.
    """
    if degrees and division != 1:
        raise ValueError("degrees can only be shown in the rasi chart (D1)")
    signs = facts.vargas[division]
    if reference not in signs:
        raise ValueError(f"unknown reference {reference!r}")
    cells: dict[Rashi, list[str]] = {sign: [] for sign in Rashi}
    for body, sign in signs.items():
        if body != LAGNA or show_lagna:  # no Lagna marker when the birth time is not known
            cells[sign].append(_label(body, facts, degrees=degrees))
    return ChartData(
        title=title or f"D{division}",
        first_house=signs[reference],
        cells={sign: tuple(labels) for sign, labels in cells.items()},
    )
