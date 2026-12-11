"""Report building blocks: a table (rows may be highlighted) and a drawn chart."""

from pydantic import BaseModel, ConfigDict

_FROZEN = ConfigDict(frozen=True)


class Row(BaseModel):
    model_config = _FROZEN

    cells: tuple[str, ...]
    highlight: bool = False


class Table(BaseModel):
    model_config = _FROZEN

    title: str
    header: tuple[str, ...]
    rows: tuple[Row, ...]


class ChartView(BaseModel):
    model_config = _FROZEN

    title: str
    svgs: tuple[str, ...]
    table: Table | None = None
    """Divisional charts: the Lagna and nine grahas with sign, sign number and house."""
    convention: str | None = None
    """Divisional charts: how this division is calculated."""
    note: str | None = None
    """Divisional charts: e.g. why an optional chart is included."""
    scope: str | None = None
    """Divisional charts: whether and where this report interprets the chart."""
