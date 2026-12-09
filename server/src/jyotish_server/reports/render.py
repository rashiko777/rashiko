"""Kundli HTML (Jinja2, autoescaped) and PDF (WeasyPrint behind a small port)."""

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
    )
    environment.filters["labelled"] = labelled
    return environment


def render_kundli_html(context: KundliContext) -> str:
    css = (TEMPLATES / "kundli.css").read_text(encoding="utf-8")
    return _environment().get_template("kundli.html.j2").render(c=context, css=css)


def render_life_html(context: LifeContext) -> str:
    css = (TEMPLATES / "kundli.css").read_text(encoding="utf-8")
    return _environment().get_template("life.html.j2").render(l=context, css=css)


def render_milan_html(context: MilanContext) -> str:
    css = (TEMPLATES / "kundli.css").read_text(encoding="utf-8")
    return _environment().get_template("milan.html.j2").render(m=context, css=css)


def render_preview_html(document: "PreviewDocument") -> str:
    css = (TEMPLATES / "kundli.css").read_text(encoding="utf-8")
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
