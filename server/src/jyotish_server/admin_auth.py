"""Rule Studio sign-in (ADR-0014): single-use email links for allow-listed admins, server-side
sessions. No passwords. Every sign-in and sign-out is audited by session, never by address."""

import datetime as dt
import hashlib
import hmac
import secrets
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

import structlog
from sqlalchemy import select
from sqlalchemy.orm import Session

from jyotish_server.db import AdminLoginLink, AdminSession, AuditLog, Job
from jyotish_server.delivery import Email, EmailSender, MailSettings
from jyotish_server.jobs import JobKind, enqueue
from jyotish_server.privacy import BlindIndexer, Envelope, normalise_email

log = structlog.get_logger()

SEND_ADMIN_LINK: Final = "send_admin_link"
LINK_VALID: Final = dt.timedelta(minutes=15)
SESSION_VALID: Final = dt.timedelta(hours=12)
COOKIE: Final = "rashiko_admin"


def _hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def link_context(link_id: uuid.UUID) -> str:
    return f"admin_link:{link_id}"


def session_context(session_id: uuid.UUID) -> str:
    return f"admin_session:{session_id}"


@dataclass(frozen=True)
class SignedIn:
    session_id: uuid.UUID
    token: str
    expires_at: dt.datetime


@dataclass(frozen=True)
class Admin:
    session_id: uuid.UUID
    email: str


@dataclass(frozen=True)
class AdminAuth:
    admins: frozenset[str]
    """Allow-listed addresses (ADMIN_EMAILS), any case."""
    envelope: Envelope
    indexer: BlindIndexer
    sender: EmailSender
    mail: MailSettings
    clock: Callable[[], dt.datetime]

    def kinds(self) -> dict[str, JobKind]:
        return {SEND_ADMIN_LINK: JobKind(self.send_link)}

    def _allowed_indexes(self) -> set[bytes]:
        return {self.indexer.email(a) for a in self.admins}

    def _new_link(self, session: Session, email: str, *, to_send: bool) -> tuple[uuid.UUID, str]:
        now = self.clock()
        link_id, token = uuid.uuid4(), secrets.token_urlsafe(32)
        session.add(
            AdminLoginLink(
                id=link_id,
                email_index=self.indexer.email(email),
                link_ct=(
                    self.envelope.seal_json(
                        {"email": email, "token": token}, context=link_context(link_id)
                    )
                    if to_send
                    else None
                ),
                token_hash=_hash(token),
                created_at=now,
                expires_at=now + LINK_VALID,
            )
        )
        return link_id, token

    def _is_admin(self, email: str) -> bool:
        return normalise_email(email) in {normalise_email(a) for a in self.admins}

    def request_link(self, session: Session, email: str) -> None:
        """Queue a sign-in link if the address is an admin. Callers answer the same way always."""
        if not self._is_admin(email):
            log.info("admin_link_refused")
            return
        link_id, _ = self._new_link(session, email, to_send=True)
        enqueue(session, SEND_ADMIN_LINK, now=self.clock(), ref_id=link_id, max_attempts=3)

    def issue_link(self, session: Session, email: str) -> str | None:
        """A sign-in link handed straight to the operator, not emailed: for ``admin_link``, run
        on the server (only someone who can log in to the server can get one). Same rules as an
        emailed link: single use, 15 minutes, allow-listed address. None if not an admin."""
        if not self._is_admin(email):
            return None
        link_id, token = self._new_link(session, email, to_send=False)
        session.add(AuditLog(actor="operator", action="admin_link_issued_on_server"))
        return self.link_url(link_id, token)

    def link_url(self, link_id: uuid.UUID, token: str) -> str:
        return f"{self.mail.public_base_url.rstrip('/')}/admin/sign-in#{link_id}.{token}"

    def send_link(self, session: Session, job: Job) -> None:
        link = session.get(AdminLoginLink, job.ref_id, with_for_update=True)
        if link is None or link.link_ct is None:
            return
        secret = self.envelope.open_json(link.link_ct, context=link_context(link.id))
        url = self.link_url(link.id, secret["token"])
        minutes = int(LINK_VALID.total_seconds() // 60)
        self.sender.send(
            Email(
                to=secret["email"],
                subject=f"Sign in to the {self.mail.brand} Rule Studio",
                text=(
                    f"Open this link within {minutes} minutes to sign in:\n\n{url}\n\n"
                    "If you did not ask to sign in, ignore this email."
                ),
            ),
            self.mail.sender_address,
        )
        link.link_ct = None

    def sign_in(self, session: Session, link_id: uuid.UUID, token: str) -> SignedIn | None:
        """Exchange a valid, unused, unexpired link for a session. None otherwise."""
        now = self.clock()
        link = session.get(AdminLoginLink, link_id, with_for_update=True)
        expected = link.token_hash if link else _hash(secrets.token_urlsafe(32))
        if link is None or not hmac.compare_digest(expected, _hash(token)):
            return None
        if link.used_at is not None or link.expires_at <= now:
            return None
        if link.email_index not in self._allowed_indexes():
            return None  # removed from the allow-list since the link was sent
        link.used_at = now
        session_id, session_token = uuid.uuid4(), secrets.token_urlsafe(32)
        email = self._email_for(link.email_index)
        session.add(
            AdminSession(
                id=session_id,
                email_index=link.email_index,
                email_ct=self.envelope.seal(email.encode(), context=session_context(session_id)),
                token_hash=_hash(session_token),
                created_at=now,
                expires_at=now + SESSION_VALID,
            )
        )
        session.add(AuditLog(actor=f"admin:{str(session_id)[:8]}", action="admin_signed_in"))
        return SignedIn(session_id, session_token, now + SESSION_VALID)

    def _email_for(self, index: bytes) -> str:
        return next(a for a in self.admins if self.indexer.email(a) == index)

    def current(self, session: Session, token: str | None) -> Admin | None:
        """The signed-in admin for a session cookie, if still valid and still allow-listed."""
        if not token:
            return None
        row = session.scalars(
            select(AdminSession).where(AdminSession.token_hash == _hash(token))
        ).one_or_none()
        now = self.clock()
        if row is None or row.revoked_at is not None or row.expires_at <= now:
            return None
        if row.email_index not in self._allowed_indexes():
            return None
        email = self.envelope.open(row.email_ct, context=session_context(row.id)).decode()
        return Admin(session_id=row.id, email=email)

    def sign_out(self, session: Session, token: str | None) -> None:
        if not token:
            return
        row = session.scalars(
            select(AdminSession).where(AdminSession.token_hash == _hash(token))
        ).one_or_none()
        if row is not None and row.revoked_at is None:
            row.revoked_at = self.clock()
            session.add(AuditLog(actor=f"admin:{str(row.id)[:8]}", action="admin_signed_out"))
