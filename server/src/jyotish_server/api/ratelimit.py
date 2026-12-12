"""Rate limits on public actions (abuse protection), counted in Postgres so they hold across
API processes. Clients are told apart by a keyed hash of their address; nothing else is stored.

Behind the website (and later Caddy or ngrok) the client address comes from X-Forwarded-For,
which uvicorn only trusts from the proxy itself (127.0.0.1 by default, FORWARDED_ALLOW_IPS).
"""

import datetime as dt
import math
from collections.abc import Callable
from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy.dialects.postgresql import insert

from jyotish_server.api.deps import Services, services
from jyotish_server.db import RateLimitWindow


@dataclass(frozen=True)
class Limit:
    requests: int
    seconds: int


MINUTE, HOUR = 60, 3600
LIMITS: dict[str, tuple[Limit, ...]] = {
    "preview": (Limit(30, MINUTE), Limit(300, HOUR)),
    "preview_pdf": (Limit(6, MINUTE), Limit(40, HOUR)),
    "insights": (Limit(30, MINUTE), Limit(300, HOUR)),
    "places": (Limit(120, MINUTE),),
    "panchang": (Limit(60, MINUTE), Limit(600, HOUR)),
    "milan": (Limit(20, MINUTE), Limit(200, HOUR)),
    "order": (Limit(20, HOUR),),
    "payment": (Limit(40, HOUR),),
    "admin_link": (Limit(5, HOUR),),
    "deletion": (Limit(5, HOUR),),
    "events": (Limit(120, MINUTE), Limit(2000, HOUR)),
}
"""Per client. Generous for people, tight enough that a script cannot flood the service."""


class RateLimitedError(Exception):
    def __init__(self, retry_after: int) -> None:
        super().__init__(f"rate limited; retry after {retry_after} s")
        self.retry_after = retry_after


def _window_start(now: dt.datetime, seconds: int) -> dt.datetime:
    epoch = int(now.timestamp())
    return dt.datetime.fromtimestamp(epoch - epoch % seconds, tz=dt.UTC)


def check(svc: Services, action: str, client: str) -> None:
    """Count one request; raise :class:`RateLimitedError` if any window is over its limit.
    Counted in its own transaction, so rejected or failing requests still count."""
    if not svc.settings.rate_limits_enabled:
        return
    now = svc.clock()
    blocked_for = 0
    with svc.engine.begin() as conn:
        for limit in svc.limits.get(action, ()):
            start = _window_start(now, limit.seconds)
            key = svc.indexer.token("ratelimit", f"{action}:{limit.seconds}:{client}")
            statement = (
                insert(RateLimitWindow)
                .values(key=key, window_start=start, hits=1)
                .on_conflict_do_update(
                    index_elements=["key", "window_start"],
                    set_={"hits": RateLimitWindow.hits + 1},
                )
                .returning(RateLimitWindow.hits)
            )
            hits = conn.execute(statement).scalar_one()
            if hits > limit.requests:
                ends = start + dt.timedelta(seconds=limit.seconds)
                blocked_for = max(blocked_for, math.ceil((ends - now).total_seconds()))
    if blocked_for:
        raise RateLimitedError(max(1, blocked_for))


def rate_limited(action: str) -> Callable[..., None]:
    """A route dependency: ``dependencies=[Depends(rate_limited("preview"))]``."""

    def dependency(request: Request, svc: Services = Depends(services)) -> None:  # noqa: B008
        client = request.client.host if request.client else "unknown"
        check(svc, action, client)

    return dependency
