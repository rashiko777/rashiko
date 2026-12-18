"""SVG drawings of a :class:`ChartData` in the two traditional layouts.

* **South Indian**: signs are fixed (Pisces top-left, then clockwise); the first house is marked
  with a diagonal stroke in its corner.
* **North Indian**: houses are fixed (1st at top centre, then counter-clockwise); each house shows
  its sign number (Aries = 1).

Every house/sign region is a ``<g>`` with ``data-house`` and ``data-sign`` attributes, so tests (and
anyone inspecting a PDF's source) can check placements without looking at pixels.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from xml.etree import ElementTree as ET

from jyotish_engine.domain import Rashi
from jyotish_server.charts.layout import ChartData

Point = tuple[float, float]


@dataclass(frozen=True)
class ChartStyle:
    """Look of the drawings. Defaults are plain black-on-white for print."""

    size: float = 320
    stroke: str = "#222222"
    stroke_width: float = 1.2
    background: str = "#ffffff"
    text_color: str = "#111111"
    lagna_color: str = "#8a1c1c"
    muted_color: str = "#777777"
    lagna_fill: str | None = None
    """Fills the first house, so the eye finds the Lagna at once."""
    font_family: str = "DejaVu Sans, Arial, sans-serif"
    font_size: float = 12
    title_size: float = 16


# --------------------------------------------------------------------------- shared helpers


def _svg_root(style: ChartStyle, title: str) -> ET.Element:
    root = ET.Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "viewBox": f"0 0 {style.size:g} {style.size:g}",
            "width": f"{style.size:g}",
            "height": f"{style.size:g}",
            "role": "img",
            "font-family": style.font_family,
        },
    )
    ET.SubElement(root, "title").text = title
    ET.SubElement(
        root,
        "rect",
        {
            "x": "0",
            "y": "0",
            "width": f"{style.size:g}",
            "height": f"{style.size:g}",
            "fill": style.background,
            "stroke": style.stroke,
            "stroke-width": f"{style.stroke_width * 1.5:g}",
        },
    )
    return root


def _line(parent: ET.Element, a: Point, b: Point, style: ChartStyle) -> None:
    ET.SubElement(
        parent,
        "line",
        {
            "x1": f"{a[0]:.2f}",
            "y1": f"{a[1]:.2f}",
            "x2": f"{b[0]:.2f}",
            "y2": f"{b[1]:.2f}",
            "stroke": style.stroke,
            "stroke-width": f"{style.stroke_width:g}",
        },
    )


def _fill(parent: ET.Element, corners: Sequence[Point], colour: str) -> None:
    points = " ".join(f"{x:.2f},{y:.2f}" for x, y in corners)
    ET.SubElement(parent, "polygon", {"points": points, "fill": colour})


def _text(
    parent: ET.Element,
    text: str,
    at: Point,
    style: ChartStyle,
    *,
    size: float | None = None,
    color: str | None = None,
    css_class: str = "label",
) -> None:
    element = ET.SubElement(
        parent,
        "text",
        {
            "x": f"{at[0]:.2f}",
            "y": f"{at[1]:.2f}",
            "font-size": f"{size or style.font_size:g}",
            "fill": color or style.text_color,
            "text-anchor": "middle",
            "dominant-baseline": "central",
            "class": css_class,
        },
    )
    element.text = text


def _text_width(text: str, style: ChartStyle) -> float:
    """Approximate rendered width (average glyph is ~0.6 em in sans-serif fonts)."""
    return len(text) * style.font_size * 0.6


def _labels(
    parent: ET.Element, labels: Sequence[str], centre: Point, max_width: float, style: ChartStyle
) -> None:
    """Labels in rows that fit ``max_width``, the block centred on ``centre``."""
    if not labels:
        return
    gap = style.font_size * 0.6
    column = max(_text_width(label, style) for label in labels) + gap
    per_line = max(1, int((max_width + gap) // column))
    lines = [labels[i : i + per_line] for i in range(0, len(labels), per_line)]
    line_height = style.font_size * 1.25
    top = centre[1] - line_height * (len(lines) - 1) / 2
    for row, line in enumerate(lines):
        left = centre[0] - column * (len(line) - 1) / 2
        for col, label in enumerate(line):
            is_lagna = label.startswith("As")
            _text(
                parent,
                label,
                (left + col * column, top + row * line_height),
                style,
                color=style.lagna_color if is_lagna else None,
            )


def _to_string(root: ET.Element) -> str:
    return ET.tostring(root, encoding="unicode")


# --------------------------------------------------------------------------- South Indian

_SOUTH_GRID: dict[Rashi, tuple[int, int]] = {
    Rashi.PISCES: (0, 0),
    Rashi.ARIES: (1, 0),
    Rashi.TAURUS: (2, 0),
    Rashi.GEMINI: (3, 0),
    Rashi.CANCER: (3, 1),
    Rashi.LEO: (3, 2),
    Rashi.VIRGO: (3, 3),
    Rashi.LIBRA: (2, 3),
    Rashi.SCORPIO: (1, 3),
    Rashi.SAGITTARIUS: (0, 3),
    Rashi.CAPRICORN: (0, 2),
    Rashi.AQUARIUS: (0, 1),
}
"""Sign -> (column, row) in the 4x4 grid; the centre 2x2 holds the title."""


def south_indian_svg(data: ChartData, style: ChartStyle | None = None) -> str:
    style = style or ChartStyle()
    cell = style.size / 4
    root = _svg_root(style, data.title)
    if style.lagna_fill:
        col, row = _SOUTH_GRID[data.first_house]
        x, y = col * cell, row * cell
        corners = ((x, y), (x + cell, y), (x + cell, y + cell), (x, y + cell))
        _fill(root, corners, style.lagna_fill)
    for k in (1, 2, 3):
        _line(root, (k * cell, 0), (k * cell, cell), style)
        _line(root, (k * cell, 3 * cell), (k * cell, style.size), style)
        _line(root, (0, k * cell), (cell, k * cell), style)
        _line(root, (3 * cell, k * cell), (style.size, k * cell), style)
    _line(root, (cell, cell), (3 * cell, cell), style)
    _line(root, (cell, 3 * cell), (3 * cell, 3 * cell), style)
    _line(root, (cell, cell), (cell, 3 * cell), style)
    _line(root, (3 * cell, cell), (3 * cell, 3 * cell), style)

    for sign, (col, row) in _SOUTH_GRID.items():
        x, y = col * cell, row * cell
        group = ET.SubElement(
            root,
            "g",
            {"data-sign": sign.english, "data-house": str(data.house_of(sign))},
        )
        if sign is data.first_house:
            _line(group, (x, y + cell * 0.28), (x + cell * 0.28, y), style)
        _labels(group, data.cells[sign], (x + cell / 2, y + cell / 2), cell * 0.9, style)

    centre = (style.size / 2, style.size / 2)
    _text(root, data.title, centre, style, size=style.title_size, css_class="title")
    return _to_string(root)


# --------------------------------------------------------------------------- North Indian

_NORTH_REGIONS: dict[int, tuple[Point, ...]] = {
    1: ((0.5, 0), (0.75, 0.25), (0.5, 0.5), (0.25, 0.25)),
    2: ((0, 0), (0.5, 0), (0.25, 0.25)),
    3: ((0, 0), (0.25, 0.25), (0, 0.5)),
    4: ((0, 0.5), (0.25, 0.25), (0.5, 0.5), (0.25, 0.75)),
    5: ((0, 0.5), (0.25, 0.75), (0, 1)),
    6: ((0, 1), (0.25, 0.75), (0.5, 1)),
    7: ((0.5, 1), (0.25, 0.75), (0.5, 0.5), (0.75, 0.75)),
    8: ((0.5, 1), (0.75, 0.75), (1, 1)),
    9: ((1, 1), (0.75, 0.75), (1, 0.5)),
    10: ((1, 0.5), (0.75, 0.75), (0.5, 0.5), (0.75, 0.25)),
    11: ((1, 0.5), (0.75, 0.25), (1, 0)),
    12: ((1, 0), (0.75, 0.25), (0.5, 0)),
}
"""House -> polygon in unit coordinates (1st house at top centre, counter-clockwise)."""

_NORTH_INNER: dict[int, Point] = {
    1: (0.5, 0.5), 4: (0.5, 0.5), 7: (0.5, 0.5), 10: (0.5, 0.5),
    2: (0.25, 0.25), 3: (0.25, 0.25), 5: (0.25, 0.75), 6: (0.25, 0.75),
    8: (0.75, 0.75), 9: (0.75, 0.75), 11: (0.75, 0.25), 12: (0.75, 0.25),
}  # fmt: skip
"""The corner of each house pointing to the centre: the sign number sits next to it."""


_NORTH_WIDTH: dict[int, float] = {
    **dict.fromkeys((1, 4, 7, 10), 0.40),  # diamonds
    **dict.fromkeys((2, 6, 8, 12), 0.30),  # top and bottom triangles
    **dict.fromkeys((3, 5, 9, 11), 0.14),  # side triangles: centre only ~0.08 from the edge
}
"""Usable label width at each house's centre, as a fraction of the chart size."""


def _centroid(points: Sequence[Point]) -> Point:
    return (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))


def north_indian_svg(data: ChartData, style: ChartStyle | None = None) -> str:
    style = style or ChartStyle()
    s = style.size
    root = _svg_root(style, data.title)
    if style.lagna_fill:
        _fill(root, [(x * s, y * s) for x, y in _NORTH_REGIONS[1]], style.lagna_fill)
    _line(root, (0, 0), (s, s), style)
    _line(root, (s, 0), (0, s), style)
    for a, b in (((0.5, 0), (1, 0.5)), ((1, 0.5), (0.5, 1)), ((0.5, 1), (0, 0.5)),
                 ((0, 0.5), (0.5, 0))):  # fmt: skip
        _line(root, (a[0] * s, a[1] * s), (b[0] * s, b[1] * s), style)

    for house, polygon in _NORTH_REGIONS.items():
        sign = data.sign_of_house(house)
        group = ET.SubElement(root, "g", {"data-sign": sign.english, "data-house": str(house)})
        cx, cy = _centroid(polygon)
        ix, iy = _NORTH_INNER[house]
        number_at = (cx + 0.7 * (ix - cx), cy + 0.7 * (iy - cy))
        _text(
            group,
            str(int(sign) + 1),
            (number_at[0] * s, number_at[1] * s),
            style,
            size=style.font_size * 0.8,
            color=style.muted_color,
            css_class="sign-number",
        )
        _labels(group, data.cells[sign], (cx * s, cy * s), _NORTH_WIDTH[house] * s, style)

    ET.SubElement(root, "desc").text = data.title
    return _to_string(root)
