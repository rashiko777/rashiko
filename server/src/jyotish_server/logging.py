"""Structured logging (structlog) that never writes personal data.

Rule (architecture §7.3): logs carry order ids only. As a safety net, values under keys that
look like personal data are replaced with ``[redacted]`` before anything is written.
"""

import logging
import sys
from collections.abc import MutableMapping
from typing import Any, Final

import structlog

REDACTED: Final = "[redacted]"
PERSONAL_KEYS: Final = frozenset(
    {
        "name", "first_name", "last_name", "full_name", "email", "phone", "address",
        "birth", "birth_date", "birth_time", "dob", "date_of_birth", "time_of_birth",
        "place", "birth_place", "latitude", "longitude", "lat", "lon", "coordinates",
        "subject", "contact", "ip", "password", "token", "secret", "database_url",
    }
)  # fmt: skip
"""Keys whose values are always redacted, at any nesting depth."""


def _redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            k: REDACTED if str(k).lower() in PERSONAL_KEYS else _redact(v) for k, v in value.items()
        }
    if isinstance(value, list | tuple):
        return type(value)(_redact(v) for v in value)
    return value


def redact_personal_data(
    _logger: Any, _method: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    """structlog processor: replace values of personal-data keys."""
    for key in list(event_dict):
        if key.lower() in PERSONAL_KEYS:
            event_dict[key] = REDACTED
        else:
            event_dict[key] = _redact(event_dict[key])
    return event_dict


def configure_logging(level: str = "INFO", fmt: str = "json") -> None:
    renderer: Any = (
        structlog.processors.JSONRenderer()
        if fmt == "json"
        else structlog.dev.ConsoleRenderer(colors=False)
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            redact_personal_data,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelName(level)),
        # Resolve sys.stderr on every logger creation, not once: it can be replaced (tests,
        # process managers), and a stale reference would crash logging.
        logger_factory=lambda *_: structlog.PrintLogger(file=sys.stderr),
        cache_logger_on_first_use=False,
    )
