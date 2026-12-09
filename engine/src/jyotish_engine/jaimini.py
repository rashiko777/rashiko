"""Jaimini basics: chara (variable) karakas, Arudha padas, the Upapada and the Karakamsha.

**Chara karakas** rank the planets by degrees travelled within their sign, highest first. With
eight karakas (Parashara's scheme, the one Jagannatha Hora uses by default) Rahu is included and
counted backwards (30° minus its degree), because it moves backwards. Ranks: Atmakaraka (self),
Amatyakaraka (career), Bhratrikaraka (siblings), Matrikaraka (mother), Pitrikaraka (father),
Putrakaraka (children), Gnatikaraka (rivals, illness) and Darakaraka (spouse).

**Arudha pada** of a house: count from the house to its lord, then the same number again from the
lord. If that lands in the house itself or in the 7th from it, take the 10th from there instead
(BPHS). Scorpio and Aquarius are taken as ruled by Mars and Saturn; some Jaimini schools also weigh
Ketu and Rahu as their co-lords, which can move those two padas.
"""

from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict

from jyotish_engine.dignity import sign_lord
from jyotish_engine.domain import Graha, Rashi

_FROZEN = ConfigDict(frozen=True, extra="forbid")


class Karaka(StrEnum):
    ATMA = "Atmakaraka"
    AMATYA = "Amatyakaraka"
    BHRATRI = "Bhratrikaraka"
    MATRI = "Matrikaraka"
    PITRI = "Pitrikaraka"
    PUTRA = "Putrakaraka"
    GNATI = "Gnatikaraka"
    DARA = "Darakaraka"


KARAKA_ABBREVIATIONS: Final = {Karaka.ATMA: "AK", Karaka.AMATYA: "AmK", Karaka.BHRATRI: "BK",
                               Karaka.MATRI: "MK", Karaka.PITRI: "PiK", Karaka.PUTRA: "PK",
                               Karaka.GNATI: "GK", Karaka.DARA: "DK"}  # fmt: skip
KARAKA_GRAHAS: Final = (Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY, Graha.JUPITER,
                        Graha.VENUS, Graha.SATURN, Graha.RAHU)  # fmt: skip


class KarakaRow(BaseModel):
    model_config = _FROZEN

    karaka: Karaka
    graha: Graha
    degrees: float
    """Degrees counted for the ranking (Rahu: 30 minus its degree in the sign)."""


class Jaimini(BaseModel):
    model_config = _FROZEN

    karakas: tuple[KarakaRow, ...]
    """Atmakaraka first."""
    arudhas: dict[int, Rashi]
    """House 1-12 -> the sign of its Arudha pada (A1 = Arudha Lagna, A12 = Upapada)."""
    karakamsha: Rashi
    """The Atmakaraka's Navamsa sign."""

    @property
    def atmakaraka(self) -> Graha:
        return self.karakas[0].graha

    def karaka_of(self, graha: Graha) -> Karaka | None:
        return next((r.karaka for r in self.karakas if r.graha is graha), None)

    @property
    def arudha_lagna(self) -> Rashi:
        return self.arudhas[1]

    @property
    def upapada(self) -> Rashi:
        return self.arudhas[12]


def chara_karakas(longitudes: dict[Graha, float]) -> tuple[KarakaRow, ...]:
    """The eight chara karakas from sidereal longitudes (Sun to Saturn and Rahu)."""
    counted = {
        g: (30 - longitudes[g] % 30) if g is Graha.RAHU else longitudes[g] % 30
        for g in KARAKA_GRAHAS
    }
    ranked = sorted(KARAKA_GRAHAS, key=lambda g: -counted[g])
    return tuple(
        KarakaRow(karaka=k, graha=g, degrees=counted[g])
        for k, g in zip(Karaka, ranked, strict=True)
    )


def _nth(sign: Rashi, n: int) -> Rashi:
    """The n-th sign from ``sign`` (``sign`` itself is the 1st)."""
    return Rashi((int(sign) + n - 1) % 12)


def _count(start: Rashi, end: Rashi) -> int:
    return (int(end) - int(start)) % 12 + 1


def arudha(house_sign: Rashi, signs: dict[Graha, Rashi]) -> Rashi:
    lord_sign = signs[sign_lord(house_sign)]
    pada = _nth(lord_sign, _count(house_sign, lord_sign))
    if pada in (house_sign, _nth(house_sign, 7)):
        pada = _nth(pada, 10)
    return pada


def build_jaimini(
    longitudes: dict[Graha, float], lagna: Rashi, navamsa: dict[Graha, Rashi]
) -> Jaimini:
    signs = {g: Rashi(int(lon // 30) % 12) for g, lon in longitudes.items()}
    karakas = chara_karakas(longitudes)
    return Jaimini(
        karakas=karakas,
        arudhas={h: arudha(_nth(lagna, h), signs) for h in range(1, 13)},
        karakamsha=navamsa[karakas[0].graha],
    )
