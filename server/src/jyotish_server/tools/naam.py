"""Name letters (naam akshar): the traditional first syllable of a name, one for each pada of each
nakshatra, as in the avakahada chakra of North Indian panchangs.

To be confirmed by the verifier against a printed panchang (2026-12-10). Shravana's padas also
appear as Ju, Je, Jo, Kha in some lists; the Khi, Khu, Khe, Kho series is given here.
"""

from typing import Final

from jyotish_engine.nakshatra import Nakshatra

SYLLABLES: Final[dict[Nakshatra, tuple[tuple[str, str], ...]]] = {
    Nakshatra.ASHWINI: (("Chu", "चू"), ("Che", "चे"), ("Cho", "चो"), ("La", "ला")),
    Nakshatra.BHARANI: (("Li", "ली"), ("Lu", "लू"), ("Le", "ले"), ("Lo", "लो")),
    Nakshatra.KRITTIKA: (("A", "अ"), ("I", "ई"), ("U", "उ"), ("E", "ए")),
    Nakshatra.ROHINI: (("O", "ओ"), ("Va", "वा"), ("Vi", "वी"), ("Vu", "वू")),
    Nakshatra.MRIGASHIRA: (("Ve", "वे"), ("Vo", "वो"), ("Ka", "का"), ("Ki", "की")),
    Nakshatra.ARDRA: (("Ku", "कू"), ("Gha", "घ"), ("Nga", "ङ"), ("Chha", "छ")),
    Nakshatra.PUNARVASU: (("Ke", "के"), ("Ko", "को"), ("Ha", "हा"), ("Hi", "ही")),
    Nakshatra.PUSHYA: (("Hu", "हू"), ("He", "हे"), ("Ho", "हो"), ("Da", "डा")),
    Nakshatra.ASHLESHA: (("Di", "डी"), ("Du", "डू"), ("De", "डे"), ("Do", "डो")),
    Nakshatra.MAGHA: (("Ma", "मा"), ("Mi", "मी"), ("Mu", "मू"), ("Me", "मे")),
    Nakshatra.PURVA_PHALGUNI: (("Mo", "मो"), ("Ta", "टा"), ("Ti", "टी"), ("Tu", "टू")),
    Nakshatra.UTTARA_PHALGUNI: (("Te", "टे"), ("To", "टो"), ("Pa", "पा"), ("Pi", "पी")),
    Nakshatra.HASTA: (("Pu", "पू"), ("Sha", "ष"), ("Na", "ण"), ("Tha", "ठ")),
    Nakshatra.CHITRA: (("Pe", "पे"), ("Po", "पो"), ("Ra", "रा"), ("Ri", "री")),
    Nakshatra.SWATI: (("Ru", "रू"), ("Re", "रे"), ("Ro", "रो"), ("Ta", "ता")),
    Nakshatra.VISHAKHA: (("Ti", "ती"), ("Tu", "तू"), ("Te", "ते"), ("To", "तो")),
    Nakshatra.ANURADHA: (("Na", "ना"), ("Ni", "नी"), ("Nu", "नू"), ("Ne", "ने")),
    Nakshatra.JYESHTHA: (("No", "नो"), ("Ya", "या"), ("Yi", "यी"), ("Yu", "यू")),
    Nakshatra.MULA: (("Ye", "ये"), ("Yo", "यो"), ("Bha", "भा"), ("Bhi", "भी")),
    Nakshatra.PURVA_ASHADHA: (("Bhu", "भू"), ("Dha", "धा"), ("Pha", "फा"), ("Dha", "ढा")),
    Nakshatra.UTTARA_ASHADHA: (("Bhe", "भे"), ("Bho", "भो"), ("Ja", "जा"), ("Ji", "जी")),
    Nakshatra.SHRAVANA: (("Khi", "खी"), ("Khu", "खू"), ("Khe", "खे"), ("Kho", "खो")),
    Nakshatra.DHANISHTA: (("Ga", "गा"), ("Gi", "गी"), ("Gu", "गू"), ("Ge", "गे")),
    Nakshatra.SHATABHISHA: (("Go", "गो"), ("Sa", "सा"), ("Si", "सी"), ("Su", "सू")),
    Nakshatra.PURVA_BHADRAPADA: (("Se", "से"), ("So", "सो"), ("Da", "दा"), ("Di", "दी")),
    Nakshatra.UTTARA_BHADRAPADA: (("Du", "दू"), ("Tha", "थ"), ("Jha", "झ"), ("Na", "ञ")),
    Nakshatra.REVATI: (("De", "दे"), ("Do", "दो"), ("Cha", "चा"), ("Chi", "ची")),
}


def name_letter(nakshatra: Nakshatra, pada: int) -> tuple[str, str]:
    """(Latin, Devanagari) syllable for a nakshatra pada (1-4)."""
    if not 1 <= pada <= 4:
        raise ValueError(f"pada must be 1-4, not {pada}")
    return SYLLABLES[nakshatra][pada - 1]
