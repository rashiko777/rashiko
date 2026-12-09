"""Place-name normalisation for search: case, accents, punctuation and spacing do not matter."""

import re
import unicodedata

_NOT_ALNUM = re.compile(r"[^0-9a-z]+")


def normalise_place(text: str) -> str:
    """ "São Paulo" -> "sao paulo", "Punganūru" -> "punganuru", " New-Delhi " -> "new delhi"."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return _NOT_ALNUM.sub(" ", stripped).strip()
