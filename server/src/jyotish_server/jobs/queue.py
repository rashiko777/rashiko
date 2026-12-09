"""A small Postgres job queue (ADR-0007, amended).

* :func:`enqueue` adds a job inside the caller's transaction, so "order paid" and "generate its
  report" commit together or not at all.
* :func:`claim` takes the next ready job with ``FOR UPDATE SKIP LOCKED``: many workers can run,
  none takes the same job. Jobs left ``running`` by a crashed worker are taken again after
  ``stale_after``.
* Failures are retried with exponential backoff until ``max_attempts``, then marked ``failed``.
"""

import datetime as dt
import uuid
from typing import Final

from sqlalchemy import Connection, text
from sqlalchemy.orm import Session

from jyotish_server.db import Job

DEFAULT_MAX_ATTEMPTS: Final = 5
BACKOFF_BASE: Final = dt.timedelta(minutes=1)
BACKOFF_CAP: Final = dt.timedelta(hours=1)
STALE_AFTER: Final = dt.timedelta(minutes=15)


def enqueue(
    session: Session,
    kind: str,
    *,
    now: dt.datetime,
    order_id: uuid.UUID | None = None,
    ref_id: uuid.UUID | None = None,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    run_after: dt.datetime | None = None,
) -> uuid.UUID:
    job_id = uuid.uuid4()
    session.add(
        Job(
            id=job_id,
            kind=kind,
            order_id=order_id,
            ref_id=ref_id,
            status="queued",
            attempts=0,
            max_attempts=max_attempts,
            run_after=run_after or now,
            created_at=now,
        )
    )
    return job_id


_CLAIM = text(
    """
    UPDATE jobs SET status = 'running', locked_at = :now, attempts = attempts + 1
    WHERE id = (
        SELECT id FROM jobs
        WHERE (status = 'queued' AND run_after <= :now)
           OR (status = 'running' AND locked_at < :stale_before)
        ORDER BY run_after, created_at
        LIMIT 1
        FOR UPDATE SKIP LOCKED
    )
    RETURNING id
    """
)


def claim(
    conn: Connection, now: dt.datetime, stale_after: dt.timedelta = STALE_AFTER
) -> uuid.UUID | None:
    """Mark the next ready job running and return its id (the caller commits at once)."""
    row = conn.execute(_CLAIM, {"now": now, "stale_before": now - stale_after}).first()
    return None if row is None else row[0]


def backoff(attempts: int) -> dt.timedelta:
    """1, 2, 4, 8 … minutes, capped at an hour."""
    delay: dt.timedelta = BACKOFF_BASE * (2 ** max(attempts - 1, 0))
    return min(delay, BACKOFF_CAP)


def mark_done(job: Job, now: dt.datetime) -> None:
    job.status = "done"
    job.finished_at = now
    job.locked_at = None
    job.last_error = None


def mark_failed_attempt(job: Job, error: str, now: dt.datetime) -> bool:
    """Record a failed attempt. True if the job will be retried, False if it gave up."""
    job.last_error = error[:500]
    job.locked_at = None
    if job.attempts >= job.max_attempts:
        job.status = "failed"
        job.finished_at = now
        return False
    job.status = "queued"
    job.run_after = now + backoff(job.attempts)
    return True
