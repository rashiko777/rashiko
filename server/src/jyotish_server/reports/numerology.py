"""Numerology (Chaldean): the birth, destiny and name numbers and their readings.

Not jyotish; included because the larger Indian reports include it (decided 2026-12-07). Texts in
``numerology.yaml``.
"""

import datetime as dt
from functools import cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from jyotish_interpret.rules import Kind
from jyotish_server.reports.chapters import Chapter, Passage

_FROZEN = ConfigDict(frozen=True, extra="forbid")
CHALDEAN = {
    **dict.fromkeys("AIJQY", 1), **dict.fromkeys("BKR", 2), **dict.fromkeys("CGLS", 3),
    **dict.fromkeys("DMT", 4), **dict.fromkeys("EHNX", 5), **dict.fromkeys("UVW", 6),
    **dict.fromkeys("OZ", 7), **dict.fromkeys("FP", 8),
}  # fmt: skip
"""Chaldean letter values (no letter has 9)."""


class NumerologyTexts(BaseModel):
    model_config = _FROZEN

    intro: str
    planets: dict[int, str]
    friendly: dict[int, tuple[int, ...]]
    birth: dict[int, str]
    destiny: dict[int, str]
    name: dict[int, str]


@cache
def numerology_texts() -> NumerologyTexts:
    path = Path(__file__).parent / "numerology.yaml"
    texts = NumerologyTexts.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    for part in ("planets", "friendly", "birth", "destiny", "name"):
        if set(getattr(texts, part)) != set(range(1, 10)):
            raise ValueError(f"numerology.yaml: {part} needs the numbers 1 to 9")
    return texts


def reduce(n: int) -> int:
    """Add the digits until one remains (0 stays 0)."""
    while n > 9:
        n = sum(map(int, str(n)))
    return n


def birth_number(day: dt.date) -> int:
    return reduce(day.day)


def destiny_number(day: dt.date) -> int:
    return reduce(sum(map(int, day.strftime("%d%m%Y"))))


def name_total(name: str) -> int:
    return sum(CHALDEAN.get(c, 0) for c in name.upper())


def name_number(name: str) -> int | None:
    """None when the name has no Latin letters (e.g. written in Devanagari)."""
    total = name_total(name)
    return reduce(total) if total else None


def _passage(heading: str, text: str) -> Passage:
    return Passage(heading=heading, kind=Kind.PLACEMENT, label=None, paragraphs=(text,))


def numerology_chapter(name: str, born: dt.date) -> Chapter:
    texts = numerology_texts()
    birth, destiny, named = birth_number(born), destiny_number(born), name_number(name)

    def planet(n: int) -> str:
        return texts.planets[n]

    facts = [
        ("Birth number", f"{birth} ({planet(birth)}), from the day: {born.day}"),
        ("Destiny number", f"{destiny} ({planet(destiny)}), from {born:%d-%m-%Y}"),
    ]
    passages = [
        _passage(f"Birth number {birth}", texts.birth[birth]),
        _passage(f"Destiny number {destiny}", texts.destiny[destiny]),
    ]
    if named is not None:
        facts.append(("Name number", f"{named} ({planet(named)}), from {name_total(name)}"))
        passages.append(_passage(f"Name number {named}", texts.name[named]))
    friendly = ", ".join(map(str, texts.friendly[birth]))
    facts.append(("Friendly numbers", f"{friendly} (for birth number {birth})"))
    return Chapter(
        title="Your numbers",
        intro=texts.intro,
        facts=tuple(facts),
        passages=tuple(passages),
        group="Numerology",
        key="numerology",
    )
