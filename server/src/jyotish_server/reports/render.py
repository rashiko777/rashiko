"""Kundali HTML (Jinja2, autoescaped) and PDF (WeasyPrint behind a small port)."""

import base64
import re
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup

from jyotish_server.reports.context import KundliContext
from jyotish_server.reports.life import LifeContext
from jyotish_server.reports.milan import MilanContext

if TYPE_CHECKING:
    from jyotish_server.preview import PreviewDocument

TEMPLATES = Path(__file__).parent / "templates"
FONTS = Path(__file__).parent / "fonts"

_FONT_FACES = (
    ("Cormorant Garamond", 600, "CormorantGaramond-SemiBold.ttf"),
    ("Cormorant Garamond", 700, "CormorantGaramond-Bold.ttf"),
    ("Hind", 400, "Hind-Regular.ttf"),
    ("Hind", 500, "Hind-Medium.ttf"),
    ("Hind", 600, "Hind-SemiBold.ttf"),
)
"""The website's fonts (SIL Open Font Licence, beside them), embedded in every report."""

# The chart drawings' print colours, warmed for the ivory pages.
_CHART_COLOURS = (
    ('"#ffffff"', '"#fffaf2"'),
    ('"#222222"', '"#b07a45"'),
    ('"#111111"', '"#241b14"'),
    ('"#8a1c1c"', '"#c2410c"'),
    ('"#777777"', '"#8a7c6a"'),
    ("DejaVu Sans, Arial, sans-serif", "Hind, DejaVu Sans, sans-serif"),
)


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


def _css() -> str:
    return _font_css() + "\n" + (TEMPLATES / "kundli.css").read_text(encoding="utf-8")


def slug(title: str) -> str:
    """An anchor id from a title: "Your periods in time" -> "your-periods-in-time"."""
    return re.sub(r"[^a-z0-9]+", "-", title.casefold()).strip("-")


def themed(svg: str) -> Markup:
    """A chart drawing (our own SVG, already safe) in the report's colours and font."""
    for old, new in _CHART_COLOURS:
        svg = svg.replace(old, new)
    return Markup(svg)  # drawn by jyotish_server.charts, never user text


LABELS = ("Work and money", "Relationships", "Health and energy", "Mind and mood")
"""Paragraph labels in readings ("Work and money: ..."), shown in bold."""


def labelled(paragraph: str) -> Markup:
    """A reading paragraph as HTML, its label (if any) in bold. Everything is escaped."""
    for label in LABELS:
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
    environment.filters["slug"] = slug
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
