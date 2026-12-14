"""Nakshatra predictions: the day's Tara Bala for each of the 27 birth nakshatras
(docs/specs/nakshatra-predictions.md)."""

import datetime as dt
from functools import cache
from pathlib import Path
from typing import Final

import yaml
from pydantic import BaseModel, ConfigDict, model_validator

from jyotish_engine.domain import Graha
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.nakshatra import Nakshatra, nakshatra_position
from jyotish_engine.profile import CalculationProfile
from jyotish_server.orders.catalog import SkyPlace
from jyotish_server.tools.horoscope.common import Tone, date_label, day_window, sign_change

_FROZEN = ConfigDict(frozen=True)

TARAS: Final[dict[int, tuple[str, Tone]]] = {
    1: ("Janma", "careful"),
    2: ("Sampat", "favourable"),
    3: ("Vipat", "careful"),
    4: ("Kshema", "favourable"),
    5: ("Pratyak", "careful"),
    6: ("Sadhana", "favourable"),
    7: ("Naidhana", "careful"),
    8: ("Mitra", "favourable"),
    9: ("Parama Mitra", "favourable"),
}
"""Spec §2."""
ROUNDS: Final = ("first", "second", "third")
SOFTENED: Final = frozenset({3, 5, 7})


class NakshatraTexts(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    taras: dict[int, str]
    later_rounds: str

    @model_validator(mode="after")
    def _complete(self) -> "NakshatraTexts":
        if sorted(self.taras) != list(range(1, 10)):
            raise ValueError("taras: 1 to 9 are needed")
        return self


@cache
def nakshatra_texts() -> NakshatraTexts:
    with (Path(__file__).parent / "nakshatra.yaml").open(encoding="utf-8") as handle:
        return NakshatraTexts.model_validate(yaml.safe_load(handle))


def slug(nakshatra: Nakshatra) -> str:
    """e.g. "purva-phalguni"."""
    return nakshatra.english.lower().replace(" ", "-")


class Tara(BaseModel):
    model_config = _FROZEN

    count: int
    """1-27, the birth nakshatra being 1."""
    number: int
    """1-9."""
    name: str
    round: str
    """first, second or third."""
    tone: Tone


def tara(birth: Nakshatra, day: Nakshatra) -> Tara:
    count = (int(day) - int(birth)) % 27 + 1
    number = count % 9 or 9
    name, tone = TARAS[number]
    return Tara(count=count, number=number, name=name, round=ROUNDS[(count - 1) // 9], tone=tone)


def reading(t: Tara) -> str:
    texts = nakshatra_texts()
    text = texts.taras[t.number]
    if t.number in SOFTENED and t.round != "first":
        text += " " + texts.later_rounds.format(round=t.round)
    return text


class WeekDay(BaseModel):
    model_config = _FROZEN

    date: dt.date
    label: str
    """e.g. "Tue 15"."""
    tara: str
    tone: Tone


class BirthStarDay(BaseModel):
    model_config = _FROZEN

    slug: str
    name: str
    number: int
    """1-27 from Ashwini."""
    tara: Tara
    text: str
    later: Tara | None
    """The tara after the Moon changes nakshatra during the day."""
    later_text: str | None
    week: tuple[WeekDay, ...]
    """The next six days at sunrise."""


class NakshatraDay(BaseModel):
    model_config = _FROZEN

    date: dt.date
    date_label: str
    reference: str
    nakshatra: str
    """The day's nakshatra at sunrise."""
    until: str | None
    """When the Moon leaves it, if during the day ("HH:MM", maybe "(after midnight)")."""
    next_nakshatra: str | None
    stars: tuple[BirthStarDay, ...]


def nakshatra_day(
    day: dt.date, *, place: SkyPlace, ephemeris: Ephemeris, profile: CalculationProfile
) -> NakshatraDay:
    def star(jd: float) -> Nakshatra:
        return nakshatra_position(ephemeris.position(jd, Graha.MOON, profile).longitude).nakshatra

    window = day_window(day, place, ephemeris, profile)
    today = star(window.start)
    change = sign_change(lambda jd: int(star(jd)), window.start, window.end)
    after = Nakshatra((int(today) + 1) % 27) if change is not None else None
    week = [
        (d, star(day_window(d, place, ephemeris, profile).start))
        for d in (day + dt.timedelta(days=i) for i in range(1, 7))
    ]
    stars = []
    for birth in Nakshatra:
        t = tara(birth, today)
        later = tara(birth, after) if after is not None else None
        stars.append(
            BirthStarDay(
                slug=slug(birth),
                name=birth.english,
                number=int(birth) + 1,
                tara=t,
                text=reading(t),
                later=later,
                later_text=reading(later) if later is not None else None,
                week=tuple(
                    WeekDay(
                        date=d,
                        label=f"{d:%a} {d.day}",
                        tara=tara(birth, s).name,
                        tone=tara(birth, s).tone,
                    )
                    for d, s in week
                ),
            )
        )
    return NakshatraDay(
        date=day,
        date_label=date_label(day),
        reference=f"Sunrise at {place.label}, {window.clock(window.start)} IST",
        nakshatra=today.english,
        until=window.clock(change) if change is not None else None,
        next_nakshatra=after.english if after is not None else None,
        stars=tuple(stars),
    )
