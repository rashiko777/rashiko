"""Rajju and Vedha: two South Indian checks shown beside the Ashtakoota score, never added to it
(``data/extended_matching.yaml``)."""

from functools import cache

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from jyotish_engine.classical import DATA_DIR, Citation
from jyotish_engine.nakshatra import NAKSHATRA_COUNT, Nakshatra

_STRICT = ConfigDict(extra="forbid", frozen=True)


class ExtendedTable(BaseModel):
    model_config = _STRICT

    source: Citation
    rajju: tuple[str, ...] = Field(min_length=NAKSHATRA_COUNT, max_length=NAKSHATRA_COUNT)
    vedha: tuple[tuple[str, ...], ...]

    @model_validator(mode="after")
    def _every_nakshatra_once(self) -> "ExtendedTable":
        named = [n for group in self.vedha for n in group]
        if sorted(named) != sorted(n.english for n in Nakshatra):
            raise ValueError("vedha: every nakshatra must be in exactly one group")
        return self


@cache
def extended_table() -> ExtendedTable:
    data = yaml.safe_load((DATA_DIR / "extended_matching.yaml").read_text(encoding="utf-8"))
    return ExtendedTable.model_validate(data)


class ExtendedMatching(BaseModel):
    model_config = _STRICT

    groom_rajju: str
    bride_rajju: str
    rajju_dosha: bool
    """Both birth stars in the same rajju."""
    vedha_dosha: bool
    """The two birth stars obstruct one another."""


def extended_match(groom: Nakshatra, bride: Nakshatra) -> ExtendedMatching:
    table = extended_table()
    return ExtendedMatching(
        groom_rajju=table.rajju[groom],
        bride_rajju=table.rajju[bride],
        rajju_dosha=table.rajju[groom] == table.rajju[bride],
        vedha_dosha=groom is not bride
        and any({groom.english, bride.english} <= set(group) for group in table.vedha),
    )
