"""Kundli HTML (Jinja2, autoescaped) and PDF (WeasyPrint behind a small port)."""

import base64
import re
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup, escape

from jyotish_server.reports.chapters import LABELS, OLD_BOOKS
from jyotish_server.reports.context import KundliContext
from jyotish_server.reports.life import LifeContext
from jyotish_server.reports.milan import MilanContext

if TYPE_CHECKING:
    from jyotish_server.preview import PreviewDocument

TEMPLATES = Path(__file__).parent / "templates"
FONTS = Path(__file__).parent / "fonts"

ART = Path(__file__).parent / "art"

_FONT_FACES = (
    ("Cormorant Garamond", 600, "CormorantGaramond-SemiBold.ttf"),
    ("Cormorant Garamond", 700, "CormorantGaramond-Bold.ttf"),
    ("Figtree", 400, "Figtree-400.ttf"),
    ("Figtree", 500, "Figtree-500.ttf"),
    ("Figtree", 700, "Figtree-700.ttf"),
    ("Tiro Devanagari Hindi", 400, "TiroDevanagariHindi-Regular.ttf"),
)
"""The website's fonts (SIL Open Font Licence, beside them), embedded in every report."""

# The chart drawings' print colours, warmed for the cream pages.
_CHART_COLOURS = (
    ('"#ffffff"', '"#fffefa"'),
    ('"#222222"', '"#b7852a"'),
    ('"#111111"', '"#2a120c"'),
    ('"#8a1c1c"', '"#b4540a"'),
    ('"#777777"', '"#946313"'),
    ("DejaVu Sans, Arial, sans-serif", "Figtree, DejaVu Sans, sans-serif"),
)

HINDI = {
    "Detailed Horoscope": "विस्तृत जन्मपत्री",
    "Janma Kundli": "जन्म कुंडली",
    "Your Janma Kundli": "आपकी जन्म कुंडली",
    "Brihat Kundli": "बृहत् कुंडली",
    "Comprehensive Vedic Horoscope": "सम्पूर्ण वैदिक जन्मपत्री",
    "Career and Business Report": "करियर और व्यवसाय",
    "Marriage and Relationship Report": "विवाह और संबंध",
    "Wealth and Finance Report": "धन और वित्त",
    "Dasha and Life Predictions": "दशा और जीवन फल",
    "Divisional Charts Report": "वर्ग कुंडलियाँ",
    "Kundli Milan": "कुंडली मिलान",
    "You": "आप",
    "Your planets": "आपके ग्रह",
    "Your houses": "आपके भाव",
    "Health, studies, children, home and luck": "स्वास्थ्य, शिक्षा, संतान, घर और भाग्य",
    "Your life, area by area": "जीवन के क्षेत्र",
    "Your divisional charts": "आपकी वर्ग कुंडलियाँ",
    "Your transits": "आपके गोचर",
    "Your career, in plain words": "आपका करियर",
    "Your marriage, in plain words": "आपका विवाह",
    "Your money, in plain words": "आपका धन",
    "Career, marriage and money": "करियर, विवाह और धन",
    "Remedies": "उपाय",
    "Numerology": "अंक ज्योतिष",
    "More about your life": "जीवन के और पहलू",
    "Your periods in time": "आपकी दशाएँ",
    "Month by month": "माह दर माह",
    "Your annual charts": "वर्षफल",
    "For your astrologer": "आपके ज्योतिषी के लिए",
    "Your chart at a glance": "आपकी कुंडली एक नज़र में",
    "Your birth chart": "आपकी जन्म कुंडली",
    "Your match at a glance": "आपका मिलान एक नज़र में",
    "The two of you": "आप दोनों",
    "The eight kootas": "अष्टकूट",
    "Doshas and their exceptions": "दोष और परिहार",
    "Extended matching: Rajju and Vedha": "रज्जु और वेध",
    "Beyond the score": "गुणों से आगे",
    "How this report is calculated": "यह रिपोर्ट कैसे बनी",
}
"""The Hindi line under a report's or a part's title (the text itself is in English)."""


@cache
def _font_css() -> str:
    faces = []
    for family, weight, file in _FONT_FACES:
        data = base64.b64encode((FONTS / file).read_bytes()).decode("ascii")
        faces.append(
            f'@font-face {{ font-family: "{family}"; font-weight: {weight}; '
            f'src: url(data:font/ttf;base64,{data}) format("truetype"); }}'
        )
    return "\n".join(faces)


def _data_uri(kind: str, data: bytes) -> str:
    return f"data:{kind};base64,{base64.b64encode(data).decode('ascii')}"


@cache
def _css() -> str:
    """The stylesheet with its fonts and drawings inside (nothing is fetched when printing)."""
    mandala = (ART / "mandala.svg").read_bytes()
    css = (TEMPLATES / "kundli.css").read_text(encoding="utf-8")
    return (
        _font_css()
        + "\n"
        + css.replace("MANDALA", _data_uri("image/svg+xml", mandala)).replace(
            "FAINT", _data_uri("image/svg+xml", mandala.replace(b"#E8B44A", b"#F8E9CB"))
        )
    )


@cache
def _ganesha() -> str:
    """The cover's picture, or "" without the file (the lotus then stands in the ring)."""
    picture = ART / "ganesha.png"
    return _data_uri("image/png", picture.read_bytes()) if picture.exists() else ""


def slug(title: str) -> str:
    """An anchor id from a title: "Your periods in time" -> "your-periods-in-time"."""
    return re.sub(r"[^a-z0-9]+", "-", title.casefold()).strip("-")


def themed(svg: str) -> Markup:
    """A chart drawing (our own SVG, already safe) in the report's colours and font."""
    for old, new in _CHART_COLOURS:
        svg = svg.replace(old, new)
    return Markup(svg)  # drawn by jyotish_server.charts, never user text


PILLS = {
    "Exalted": "good",
    "Moolatrikona": "good",
    "Own": "good",
    "Debilitated": "care",
}
"""A planet's dignity, worth seeing at a glance in a table."""


def pill(cell: str) -> Markup:
    kind = PILLS.get(cell)
    return Markup('<span class="pill {}">{}</span>').format(kind, cell) if kind else escape(cell)


def labelled(paragraph: str) -> Markup:
    """A reading paragraph as HTML, its label (if any) in bold. Everything is escaped."""
    for label in (*LABELS, OLD_BOOKS):
        if paragraph.startswith(f"{label}: "):
            rest = paragraph.removeprefix(f"{label}: ")
            return Markup("<strong>{}.</strong> {}").format(label, rest)
    return Markup("{}").format(paragraph)


@cache
def _environment() -> Environment:
    environment = Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=select_autoescape(["html", "j2"]),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
        extensions=["jinja2.ext.do"],
    )
    environment.filters["labelled"] = labelled
    environment.filters["themed"] = themed
    environment.filters["pill"] = pill
    environment.filters["slug"] = slug
    environment.filters["hindi"] = lambda title: HINDI.get(title, "")
    environment.globals["ganesha"] = _ganesha
    environment.tests["le_length"] = lambda value, limit: len(value) <= limit
    return environment


def render_kundli_html(context: KundliContext) -> str:
    css = _css()
    return _environment().get_template("kundli.html.j2").render(c=context, css=css)


def render_life_html(context: LifeContext) -> str:
    css = _css()
    return _environment().get_template("life.html.j2").render(l=context, css=css)


def render_milan_html(context: MilanContext) -> str:
    css = _css()
    return _environment().get_template("milan.html.j2").render(m=context, css=css)


def render_preview_html(document: "PreviewDocument") -> str:
    css = _css()
    return _environment().get_template("preview.html.j2").render(d=document, css=css)


class PdfRenderer(Protocol):
    def render(self, html: str) -> bytes: ...


class WeasyPrintRenderer:
    """HTML -> PDF. Only inline ``data:`` resources load; nothing is fetched from the network."""

    def render(self, html: str) -> bytes:
        # Imported lazily: WeasyPrint needs the pango system library.
        from weasyprint import HTML
        from weasyprint.urls import URLFetcher

        fetcher = URLFetcher(allowed_protocols=("data",))
        pdf = HTML(string=html, url_fetcher=fetcher).write_pdf()
        if not isinstance(pdf, bytes):
            raise TypeError("WeasyPrint did not return PDF bytes")
        return pdf
