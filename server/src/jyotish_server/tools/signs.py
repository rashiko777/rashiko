"""'Know your signs': what people most often want from a birth chart without a report. The Moon
sign, nakshatra and name letters, the Lagna, the Sun sign in both zodiacs, the birth summary's
qualities, Manglik, Sade Sati now and the numerology numbers. Each row is computed from the chart's
facts (``with_transits=True`` for Sade Sati)."""

import datetime as dt

from pydantic import BaseModel, ConfigDict

from jyotish_engine.ashtakoota import MoonFacts, moon_qualities
from jyotish_engine.chrono import julian_day_ut
from jyotish_engine.dignity import sign_lord
from jyotish_engine.domain import Graha, Rashi
from jyotish_engine.facts import ChartFacts
from jyotish_engine.transits import Phase, SaturnKind
from jyotish_interpret.chart import ChartView
from jyotish_server.reports import format as fmt
from jyotish_server.reports.extended import ELEMENTS
from jyotish_server.reports.manglik import manglik_check
from jyotish_server.reports.numerology import birth_number, destiny_number, numerology_texts
from jyotish_server.tools.naam import name_letter


class Detail(BaseModel):
    model_config = ConfigDict(frozen=True)

    label: str
    value: str
    note: str | None = None


PHASE_WORDS = {
    Phase.RISING: "rising phase (Saturn in the sign before your Moon sign)",
    Phase.PEAK: "peak phase (Saturn over your Moon sign)",
    Phase.SETTING: "setting phase (Saturn in the sign after your Moon sign)",
}


def _named(sign: Rashi) -> str:
    return f"{sign.english} ({sign.sanskrit})"


def sade_sati(facts: ChartFacts, now: dt.datetime, zone: dt.tzinfo) -> Detail:
    """Whether Sade Sati (or a dhaiya) runs now, its phase and end; else when the next begins."""
    transits = facts.transits
    if transits is None:
        raise ValueError("Sade Sati needs the chart's transits (with_transits=True)")
    jd = julian_day_ut(now)

    def day(moment: dt.datetime) -> str:
        return fmt.date(moment.astimezone(zone).date())

    upcoming = [
        p for p in transits.saturn_periods if p.kind is SaturnKind.SADE_SATI and p.start_jd > jd
    ]
    following = (
        f"Not now (next from {day(upcoming[0].start)})" if upcoming else "Not in the next century"
    )
    current = next((p for p in transits.saturn_periods if p.contains(jd)), None)
    if current is None:
        return Detail(label="Sade Sati", value=following)
    if current.kind is SaturnKind.SADE_SATI:
        phase = next((p.phase for p in current.phases if p.span.contains(jd)), None)
        where = f", {PHASE_WORDS[phase]}" if phase in PHASE_WORDS else ""
        return Detail(
            label="Sade Sati",
            value=f"Yes, until {day(current.end)}{where}",
            note="Saturn's seven and a half years over the signs around your Moon sign: a time "
            "that asks for patience and steady work, and rewards it.",
        )
    house = "4th" if current.kind is SaturnKind.KANTAKA else "8th"
    return Detail(
        label="Sade Sati",
        value=following,
        note=f"{current.kind.value} (Saturn {house} from your Moon sign) runs until "
        f"{day(current.end)}: a smaller test of patience, often called dhaiya.",
    )


def sign_details(facts: ChartFacts, now: dt.datetime, zone: dt.tzinfo) -> tuple[Detail, ...]:
    planets = facts.planet_table.planets
    moon_row = planets[Graha.MOON]
    moon = MoonFacts.from_longitude(moon_row.longitude)
    qualities = moon_qualities(moon)
    latin, devanagari = name_letter(moon.nakshatra, moon.pada)
    sun = planets[Graha.SUN]
    western = Rashi.of(sun.longitude + facts.ayanamsa)
    lagna = facts.planet_table.lagna.rashi
    born = facts.input.local_date
    texts = numerology_texts()
    birth, destiny = birth_number(born), destiny_number(born)
    manglik = manglik_check(ChartView.from_facts(facts))
    return (
        Detail(
            label="Moon sign (rashi)",
            value=f"{_named(moon.sign)}, ruled by {sign_lord(moon.sign).value}",
            note="The sign the Moon was in at birth: the sign Vedic astrology reads you by, "
            "and the one to follow in the daily rashiphal.",
        ),
        Detail(
            label="Birth nakshatra",
            value=f"{moon.nakshatra.english}, pada {moon.pada}, "
            f"ruled by {moon.nakshatra.lord.value}",
        ),
        Detail(
            label="Name letters (naam akshar)",
            value=f"{latin} ({devanagari})",
            note="The traditional first syllable for a name, from the nakshatra pada.",
        ),
        Detail(
            label="Lagna (ascendant)",
            value=f"{_named(lagna)}, ruled by {sign_lord(lagna).value}",
            note="The sign rising in the east at the moment of birth; it changes every two hours "
            "or so, so it needs an accurate birth time.",
        ),
        Detail(label="Sun sign (Vedic)", value=_named(sun.rashi)),
        Detail(
            label="Sun sign (Western)",
            value=western.english,
            note=None
            if western == sun.rashi
            else "Western astrology uses the tropical zodiac, about 24° ahead of the sidereal "
            "zodiac Vedic astrology uses, so the two Sun signs often differ.",
        ),
        Detail(label="Element (tattva)", value=ELEMENTS[int(moon.sign) % 4]),
        Detail(label="Gana", value=qualities.gana),
        Detail(label="Nadi", value=qualities.nadi),
        Detail(label="Yoni", value=qualities.yoni),
        Detail(label="Manglik", value=manglik.verdict, note=manglik.definition),
        sade_sati(facts, now, zone),
        Detail(
            label="Numerology",
            value=f"Birth number {birth} ({texts.planets[birth]}), "
            f"destiny number {destiny} ({texts.planets[destiny]})",
        ),
    )
