"""What a customer submits to place an order (validated before anything is stored)."""

import datetime as dt
import unicodedata
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from jyotish_server.reports import ChartStyleChoice

NOON = dt.time(12, 0)
"""The time a chart is made for when the birth time is not known."""
EARLIEST_BIRTH = dt.date(1800, 1, 1)
"""Start of the pinned ephemeris files (1800-2399)."""


class PersonIn(BaseModel):
    """One person's birth details (the report's subject, or the second person of a matching)."""

    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    gender: Literal["male", "female", "other"] | None = None
    birth_date: dt.date
    birth_time: dt.time
    time_unsure: bool = False
    time_unknown: bool = False
    """No birth time: the report is made for 12:00 noon and leaves out what needs the time."""
    geonames_id: int = Field(gt=0)
    fold: Literal[0, 1] | None = None
    """Only when the birth time falls in a clock-change overlap: 0 = first, 1 = second."""

    @field_validator("name")
    @classmethod
    def _printable_name(cls, value: str) -> str:
        if any(unicodedata.category(ch).startswith("C") for ch in value):
            raise ValueError("name contains control characters")
        return " ".join(value.split())

    @field_validator("birth_date")
    @classmethod
    def _supported_date(cls, value: dt.date) -> dt.date:
        if value < EARLIEST_BIRTH:
            raise ValueError(f"birth dates before {EARLIEST_BIRTH.year} are not supported")
        return value

    @field_validator("birth_time")
    @classmethod
    def _naive_time(cls, value: dt.time) -> dt.time:
        if value.tzinfo is not None:
            raise ValueError("give the local clock time without a time zone")
        return value.replace(microsecond=0)

    @model_validator(mode="before")
    @classmethod
    def _noon_when_time_unknown(cls, data: object) -> object:
        if isinstance(data, dict) and data.get("time_unknown"):
            # Whatever the form sent, an unknown time is noon (and cannot also be "unsure").
            return data | {"birth_time": NOON, "time_unsure": False, "fold": None}
        return data


class OrderRequest(PersonIn):
    """The order: the first person's details at the top level (for Kundali Milan, the groom),
    plus ``partner`` for products about two people (for Kundali Milan, the bride)."""

    product_id: str = Field(max_length=64)
    email: EmailStr | None = None
    """Where the paid report is emailed. Not asked on the free site (the report is downloaded)."""
    chart_style: ChartStyleChoice = ChartStyleChoice.BOTH
    partner: PersonIn | None = None
    accept_terms: Literal[True]
    """The customer accepted the terms and privacy notice (required)."""
