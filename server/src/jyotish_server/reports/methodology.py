"""How a report was calculated, in plain words, generated from the calculation profile itself so
the text can never drift from what the engine did. Every profile option must be described here
(a test enforces it), so a new option cannot reach a report unexplained."""

from fractions import Fraction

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


_PART_RULE: dict[int, str] = {
    2: (
        "odd signs: the 1st half is Leo (the Sun's hora), the 2nd Cancer (the Moon's); "
        "even signs the reverse"
    ),
    3: "counted from the sign itself, then the 5th and 9th signs from it",
    4: "counted from the sign itself, then the 4th, 7th and 10th signs from it",
    5: (
        "odd signs: Aries, Aquarius, Sagittarius, Gemini, Libra; "
        "even signs: Taurus, Virgo, Pisces, Capricorn, Scorpio"
    ),
    6: "counted from Aries for odd signs and from Libra for even signs",
    7: "counted from the sign itself for odd signs and from the 7th sign for even signs",
    8: "counted from Aries for movable signs, Sagittarius for fixed signs and Leo for dual signs",
    9: (
        "counted continuously from Aries through the zodiac (the same as: movable signs from "
        "themselves, fixed signs from the 9th, dual signs from the 5th)"
    ),
    10: "counted from the sign itself for odd signs and from the 9th sign for even signs",
    11: "counted continuously from Aries through the zodiac",
    12: "counted from the sign itself",
    16: "counted from Aries for movable signs, Leo for fixed signs and Sagittarius for dual signs",
    20: "counted from Aries for movable signs, Sagittarius for fixed signs and Leo for dual signs",
    24: "counted from Leo for odd signs and from Cancer for even signs",
    27: (
        "counted continuously from Aries through the zodiac (fire signs from Aries, earth from "
        "Cancer, air from Libra, water from Capricorn)"
    ),
    40: "counted from Aries for odd signs and from Libra for even signs",
    45: "counted from Aries for movable signs, Leo for fixed signs and Sagittarius for dual signs",
    60: "counted from the sign itself",
}
SHODASAVARGA = frozenset({1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60})
"""The sixteen divisions of Brihat Parashara Hora Shastra; others (D5, D6, D8, D11) are later
additions, calculated as Jagannatha Hora does."""
_TRIMSAMSA = (
    "Each sign is divided into five unequal parts. Odd signs: 5° Aries (Mars), 5° Aquarius "
    "(Saturn), 8° Sagittarius (Jupiter), 7° Gemini (Mercury), 5° Libra (Venus). Even signs, in "
    "reverse: 5° Taurus (Venus), 7° Virgo (Mercury), 8° Pisces (Jupiter), 5° Capricorn (Saturn), "
    "5° Scorpio (Mars)."
)


def _part_size(division: int) -> str:
    """E.g. 16 -> "1° 52′ 30″"; 7 -> "4° 17′ 8.6″" (tenths of a second when not exact)."""
    exact = Fraction(30 * 3600, division)
    whole = int(exact)
    d, rest = divmod(whole, 3600)
    m, s = divmod(rest, 60)
    seconds = str(s) if exact == whole else f"{float(s + exact - whole):.1f}"
    parts = (
        f"{d}°" if d else "",
        f"{m}′" if m else "",
        f"{seconds}″" if exact != 0 and seconds != "0" else "",
    )
    return " ".join(p for p in parts if p)


def varga_convention(division: int, method: VargaMethod) -> str:
    """How divisional chart D``division`` is worked out with ``method``, in plain words (the
    same rules as :mod:`jyotish_engine.varga`)."""
    if method is VargaMethod.CYCLIC:
        rule = "counted continuously from Aries through the zodiac (parivritti)"
    elif method is VargaMethod.UMA_SHAMBHU_HORA:
        rule = (
            "the Uma-Shambhu hora: for a sign numbered s from Aries (0), odd signs give the "
            "signs 2s and 2s+1, even signs 2s+1 and 2s"
        )
    elif division == 30:
        return f"D30, Brihat Parashara Hora Shastra: {_TRIMSAMSA}"
    else:
        rule = _PART_RULE[division]
    if method is not VargaMethod.PARASHARA:
        source = VARGA[method]
    elif division in SHODASAVARGA:
        source = "Brihat Parashara Hora Shastra"
    else:
        source = (
            "as Jagannatha Hora calculates it (not one of the sixteen divisions of Brihat "
            "Parashara Hora Shastra)"
        )
    return (
        f"D{division}, {source}: each sign is divided into {division} equal parts of "
        f"{_part_size(division)}; {rule}."
    )
