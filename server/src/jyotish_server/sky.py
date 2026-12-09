"""The sky right now over a fixed place: the live chart on the website's home page."""

import datetime as dt

from pydantic import BaseModel, ConfigDict

from jyotish_engine.chrono import load_zone
from jyotish_engine.domain import Graha
from jyotish_engine.ephemeris import Ephemeris
from jyotish_engine.facts import BirthInput, build_chart_facts
from jyotish_engine.profile import CalculationProfile
from jyotish_server.charts import ChartStyle, chart_data, north_indian_svg
from jyotish_server.orders.catalog import SkyPlace

SKY_STYLE = ChartStyle(
    size=360,
    stroke="#5C1A1B",
    stroke_width=1.1,
    background="#FFF8EC",
    text_color="#2E1D16",
    lagna_color="#B85600",
    muted_color="#8A7360",
    font_family="Hind, Arial, sans-serif",
    font_size=13,
    title_size=16,
)


class SkyNow(BaseModel):
    model_config = ConfigDict(frozen=True)

    computed_at: dt.datetime
    place: str
    local_time: str
    """e.g. "14:05", the place's wall-clock time."""
    lagna: str
    moon_sign: str
    moon_nakshatra: str
    tithi: str
    vara: str
    svg: str


def sky_now(
    place: SkyPlace, now: dt.datetime, ephemeris: Ephemeris, profile: CalculationProfile
) -> SkyNow:
    local = now.astimezone(load_zone(place.timezone))
    facts = build_chart_facts(
        BirthInput(
            local_date=local.date(),
            local_time=local.time().replace(microsecond=0, tzinfo=None),
            latitude=place.latitude,
            longitude=place.longitude,
            timezone=place.timezone,
            fold=1 if local.fold else 0,
        ),
        profile,
        ephemeris,
        as_of=now,
    )
    moon = facts.planet_table.planets[Graha.MOON]
    data = chart_data(facts, title=f"{place.label} now")
    return SkyNow(
        computed_at=now,
        place=place.label,
        local_time=local.strftime("%H:%M"),
        lagna=facts.planet_table.lagna.rashi.english,
        moon_sign=moon.rashi.english,
        moon_nakshatra=moon.nakshatra.english,
        tithi=facts.panchanga.tithi.display,
        vara=facts.panchanga.vara.english,
        svg=north_indian_svg(data, SKY_STYLE),
    )
