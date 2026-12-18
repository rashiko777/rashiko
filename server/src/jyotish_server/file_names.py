"""What a downloaded report is called: the name given with the order, then the kind of report
("Ananya-Rao_Career-and-Business-Report.pdf")."""

import re
import unicodedata
from collections.abc import Iterable
from urllib.parse import quote

_MAX_NAME = 60


def _part(text: str) -> str:
    """Letters, marks and digits of any script; everything else becomes a single hyphen."""
    kept = (c if unicodedata.category(c)[0] in "LMN" else " " for c in text.replace("'", ""))
    return "-".join("".join(kept).split())


def report_filename(names: Iterable[str], report: str) -> str:
    people = [p for p in (_part(n)[:_MAX_NAME].strip("-") for n in names) if p]
    return "_".join(filter(None, ["-and-".join(people), _part(report)])) + ".pdf"


def content_disposition(filename: str) -> str:
    """The download header: the real name (RFC 6266), and a plain one for old browsers."""
    plain = unicodedata.normalize("NFKD", filename).encode("ascii", "ignore").decode()
    plain = re.sub(r"^[-_]+", "", plain)
    header = f'attachment; filename="{plain}"'
    return header if plain == filename else f"{header}; filename*=UTF-8''{quote(filename)}"
