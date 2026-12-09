"""The worker: claims jobs and runs their handlers, one transaction per attempt.

Run with ``make worker``. A handler does its work and the job is marked done in the *same*
transaction, so effects and completion commit together. On an exception everything the handler
did is rolled back and the attempt is recorded separately.
"""

import datetime as dt
import signal
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import structlog
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from jyotish_server.db import Job
from jyotish_server.jobs.queue import STALE_AFTER, claim, mark_done, mark_failed_attempt

log = structlog.get_logger()

Clock = Callable[[], dt.datetime]
Handler = Callable[[Session, Job], None]
GiveUp = Callable[[Session, Job], None]


@dataclass(frozen=True)
class JobKind:
    handler: Handler
    on_give_up: GiveUp | None = None
    """Called (in its own transaction) when the last attempt failed, e.g. mark the order failed."""


class Worker:
    def __init__(
        self,
        engine: Engine,
        kinds: dict[str, JobKind],
        *,
        clock: Clock = lambda: dt.datetime.now(dt.UTC),
        stale_after: dt.timedelta = STALE_AFTER,
    ) -> None:
        self._engine = engine
        self._kinds = kinds
        self._clock = clock
        self._stale_after = stale_after

    def run_once(self) -> bool:
        """Run one ready job, if any. Returns whether a job was attempted."""
        with self._engine.begin() as conn:
            job_id = claim(conn, self._clock(), self._stale_after)
        if job_id is None:
            return False
        self._attempt(job_id)
        return True

    def _attempt(self, job_id: uuid.UUID) -> None:
        error: str | None = None
        with Session(self._engine) as session:
            job = session.get(Job, job_id)
            assert job is not None
            fields: dict[str, Any] = {
                "job_id": str(job.id),
                "kind": job.kind,
                "order_id": str(job.order_id),
                "attempt": job.attempts,
            }
            kind = self._kinds.get(job.kind)
            try:
                if kind is None:
                    raise LookupError(f"no handler for job kind {job.kind!r}")
                kind.handler(session, job)
                mark_done(job, self._clock())
                session.commit()
                log.info("job_done", **fields)
                return
            except Exception as exc:
                session.rollback()
                # Only the type: messages can contain personal data (e.g. validation errors).
                error = type(exc).__name__
                log.warning("job_attempt_failed", error=error, **fields)
        self._record_failure(job_id, error)

    def _record_failure(self, job_id: uuid.UUID, error: str) -> None:
        with Session(self._engine) as session:
            job = session.get(Job, job_id, with_for_update=True)
            assert job is not None
            retrying = mark_failed_attempt(job, error, self._clock())
            if not retrying:
                kind = self._kinds.get(job.kind)
                if kind is not None and kind.on_give_up is not None:
                    kind.on_give_up(session, job)
                log.error("job_gave_up", job_id=str(job.id), kind=job.kind, error=error)
            session.commit()

    def run_forever(self, stop: threading.Event, idle_sleep: float = 1.0) -> None:
        while not stop.is_set():
            if not self.run_once():
                stop.wait(idle_sleep)


def install_signal_handlers(stop: threading.Event) -> None:
    """SIGTERM/SIGINT finish the current job, then stop (docker stop, Ctrl-C)."""
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
