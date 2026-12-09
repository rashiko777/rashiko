"""Sources as customers see them: placeholders kept for the verifier are left out.

Rule files record what is still to be checked ("chapter number to be verified", "text to be
confirmed by the verifier"); that is for the Rule Studio, not for a report.
"""

import re

from jyotish_engine.classical import Citation

_PENDING = re.compile(r"verif|confirm|unknown|to be checked", re.IGNORECASE)
_PENDING_BRACKETS = re.compile(r"\s*\([^)]*\)")


def _clean(text: str | None) -> str:
    if not text:
        return ""
    without = _PENDING_BRACKETS.sub(lambda m: "" if _PENDING.search(m[0]) else m[0], text)
    parts = [p.strip() for p in re.split(r"[;]", without)]
    return "; ".join(p for p in parts if p and not _PENDING.search(p)).strip(" ,")


def public_citation(source: Citation) -> str:
    """e.g. "Phaladeepika, Effects of the planets in the houses (chapter 8)"; no placeholders."""
    parts = [_clean(source.text), _clean(source.chapter)]
    verse = _clean(source.verse)
    if verse:
        parts.append(f"verse {verse}")
    return ", ".join(p for p in parts if p)
