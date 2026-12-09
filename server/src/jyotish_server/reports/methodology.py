"""How a report was calculated, in plain words, generated from the calculation profile itself so
the text can never drift from what the engine did. Every profile option must be described here
(a test enforces it), so a new option cannot reach a report unexplained."""

from jyotish_engine.profile import (
    Ayanamsa,
    BhavaSystem,
    CalculationProfile,
    DashaYear,
    NodeType,
    PositionType,
    SunriseDefinition,
    VargaMethod,
)

AYANAMSA = {
    Ayanamsa.TRUE_CHITRAPAKSHA: (
        "Sidereal zodiac with the True Chitrapaksha (Lahiri) ayanamsa: the star Chitra (Spica) is "
        "held at exactly 180°, calculated for the moment of birth"
    ),
    Ayanamsa.LAHIRI: (
        "Sidereal zodiac with the Lahiri ayanamsa of the Indian Calendar Reform Committee"
    ),
    Ayanamsa.RAMAN: "Sidereal zodiac with B. V. Raman's ayanamsa",
    Ayanamsa.KRISHNAMURTI: "Sidereal zodiac with the Krishnamurti (KP) ayanamsa",
    Ayanamsa.YUKTESHWAR: "Sidereal zodiac with Sri Yukteshwar's ayanamsa",
}
POSITIONS = {
    PositionType.TRUE: (
        "Swiss Ephemeris, geocentric true positions (as from the Earth's centre, without "
        "light-time and aberration corrections)"
    ),
    PositionType.APPARENT: "Swiss Ephemeris, geocentric apparent positions",
}
NODES = {
    NodeType.MEAN: "Mean nodes (the average path of Rahu; Ketu exactly opposite)",
    NodeType.TRUE: "True (osculating) nodes; Ketu exactly opposite Rahu",
}
SUNRISE = {
    SunriseDefinition.HINDU: (
        "The centre of the Sun's disc on the eastern horizon, without atmospheric refraction "
        "(the traditional Hindu sunrise); the Vedic day and panchanga begin then"
    ),
    SunriseDefinition.DISC_CENTRE_REFRACTION: (
        "The centre of the Sun's disc on the horizon, with refraction"
    ),
    SunriseDefinition.UPPER_LIMB_REFRACTION: (
        "The Sun's upper edge visible on the horizon, with refraction"
    ),
}
DASHA_YEAR = {
    DashaYear.SOLAR: (
        "one dasha year is the time the Sun takes to return to the same sidereal position "
        "(about 365.26 days), following its actual motion"
    ),
    DashaYear.SIDEREAL: "one dasha year is a fixed 365.256 days",
    DashaYear.TROPICAL: "one dasha year is a fixed 365.242 days",
    DashaYear.JULIAN: "one dasha year is a fixed 365.25 days",
    DashaYear.SAVANA: "one dasha year is a fixed 360 days",
}
HOUSES = {
    BhavaSystem.EQUAL: "Equal houses of 30° with the Lagna degree in the middle of the 1st house",
    BhavaSystem.SRIPATI: "Sripati houses (quadrants between the Lagna and midheaven trisected)",
}
VARGA = {
    VargaMethod.PARASHARA: "Parashara's rule",
    VargaMethod.CYCLIC: "counted continuously through the zodiac (parivritti)",
    VargaMethod.UMA_SHAMBHU_HORA: "the Uma-Shambhu hora",
}


def methodology(profile: CalculationProfile) -> tuple[tuple[str, str], ...]:
    special = sorted(profile.varga_methods.items())
    vargas = "Brihat Parashara Hora Shastra's rules" + "".join(
        f"; D{division} by {VARGA[method]}" for division, method in special
    )
    return (
        ("Zodiac", AYANAMSA[profile.ayanamsa]),
        ("Planet positions", POSITIONS[profile.position_type]),
        ("Rahu and Ketu", NODES[profile.node_type]),
        ("Sunrise", SUNRISE[profile.sunrise]),
        ("Houses", HOUSES[profile.bhava_system]),
        ("Divisional charts", vargas),
        (
            "Vimshottari dasha",
            "From the Moon's exact position within its nakshatra at birth; "
            + DASHA_YEAR[profile.dasha_year],
        ),
        ("Ashtakavarga", "Parashara's benefic points (Brihat Parashara Hora Shastra)"),
    )
