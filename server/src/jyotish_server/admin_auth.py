"""Rule Studio sign-in (ADR-0014): single-use links for admins, server-side sessions. No
passwords. Every sign-in and sign-out is audited by session, never by address.

Owners are the addresses in ADMIN_EMAILS (the server's settings). An owner can give others
access from the dashboard: the dashboard makes an invite (a sign-in link valid for a week) for
the owner to send, and lists everyone with access and every signed-in device, each removable.
A device can be trusted at sign-in: it then stays signed in for 90 days instead of 12 hours."""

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

from jyotish_server.db import AdminLoginLink, AdminMember, AdminSession, AuditLog, Job
from jyotish_server.delivery import Email, EmailSender, MailSettings
from jyotish_server.jobs import JobKind, enqueue
from jyotish_server.privacy import BlindIndexer, Envelope, normalise_email

log = structlog.get_logger()

SEND_ADMIN_LINK: Final = "send_admin_link"
LINK_VALID: Final = dt.timedelta(minutes=15)
INVITE_VALID: Final = dt.timedelta(days=7)
SESSION_VALID: Final = dt.timedelta(hours=12)
TRUSTED_VALID: Final = dt.timedelta(days=90)
COOKIE: Final = "rashiko_admin"


def _hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def link_context(link_id: uuid.UUID) -> str:
    return f"admin_link:{link_id}"


def session_context(session_id: uuid.UUID) -> str:
    return f"admin_session:{session_id}"


def member_context(member_id: uuid.UUID) -> str:
    return f"admin_member:{member_id}"


@dataclass(frozen=True)
class SignedIn:
    session_id: uuid.UUID
    token: str
    expires_at: dt.datetime


@dataclass(frozen=True)
class Admin:
    session_id: uuid.UUID
    email: str
    owner: bool = False


@dataclass(frozen=True)
class Device:
    session_id: uuid.UUID
    device: str | None
    trusted: bool
    signed_in_at: dt.datetime
    last_seen_at: dt.datetime | None
    expires_at: dt.datetime
    current: bool


@dataclass(frozen=True)
class Person:
    id: uuid.UUID | None
    """None for an owner (they are in the server's settings and cannot be removed here)."""
    email: str
    owner: bool
    added_at: dt.datetime | None
    devices: tuple[Device, ...]


@dataclass(frozen=True)
class Invite:
    url: str
    expires_at: dt.datetime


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

    def _owner_indexes(self) -> set[bytes]:
        return {self.indexer.email(a) for a in self.admins}

    def _members(self, session: Session) -> list[AdminMember]:
        return list(
            session.scalars(select(AdminMember).where(AdminMember.removed_at.is_(None))).all()
        )

    def _allowed_indexes(self, session: Session) -> set[bytes]:
        return self._owner_indexes() | {m.email_index for m in self._members(session)}

    def _new_link(
        self,
        session: Session,
        email: str,
        *,
        to_send: bool,
        valid: dt.timedelta = LINK_VALID,
    ) -> tuple[uuid.UUID, str]:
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
                expires_at=now + valid,
            )
        )
        return link_id, token

    def is_owner(self, email: str) -> bool:
        return normalise_email(email) in {normalise_email(a) for a in self.admins}

    def _is_admin(self, session: Session, email: str) -> bool:
        return self.indexer.email(email) in self._allowed_indexes(session)

    def request_link(self, session: Session, email: str) -> None:
        """Queue a sign-in link if the address is an admin. Callers answer the same way always."""
        if not self._is_admin(session, email):
            log.info("admin_link_refused")
            return
        link_id, _ = self._new_link(session, email, to_send=True)
        enqueue(session, SEND_ADMIN_LINK, now=self.clock(), ref_id=link_id, max_attempts=3)

    def issue_link(self, session: Session, email: str) -> str | None:
        """A sign-in link handed straight to the operator, not emailed: for ``admin_link``, run
        on the server (only someone who can log in to the server can get one). Same rules as an
        emailed link: single use, 15 minutes, allow-listed address. None if not an admin."""
        if not self._is_admin(session, email):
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

    def sign_in(
        self,
        session: Session,
        link_id: uuid.UUID,
        token: str,
        *,
        trusted: bool = False,
        device: str | None = None,
    ) -> SignedIn | None:
        """Exchange a valid, unused, unexpired link for a session (90 days on a trusted device,
        12 hours otherwise). None otherwise."""
        now = self.clock()
        link = session.get(AdminLoginLink, link_id, with_for_update=True)
        expected = link.token_hash if link else _hash(secrets.token_urlsafe(32))
        if link is None or not hmac.compare_digest(expected, _hash(token)):
            return None
        if link.used_at is not None or link.expires_at <= now:
            return None
        if link.email_index not in self._allowed_indexes(session):
            return None  # removed since the link was made
        link.used_at = now
        session_id, session_token = uuid.uuid4(), secrets.token_urlsafe(32)
        email = self._email_for(session, link.email_index)
        expires = now + (TRUSTED_VALID if trusted else SESSION_VALID)
        session.add(
            AdminSession(
                id=session_id,
                email_index=link.email_index,
                email_ct=self.envelope.seal(email.encode(), context=session_context(session_id)),
                token_hash=_hash(session_token),
                created_at=now,
                expires_at=expires,
                trusted=trusted,
                device=device[:60] if device else None,
                last_seen_at=now,
            )
        )
        session.add(
            AuditLog(
                actor=f"admin:{str(session_id)[:8]}",
                action="admin_signed_in_trusted" if trusted else "admin_signed_in",
            )
        )
        return SignedIn(session_id, session_token, expires)

    def _email_for(self, session: Session, index: bytes) -> str:
        owner = next((a for a in self.admins if self.indexer.email(a) == index), None)
        if owner is not None:
            return owner
        member = session.scalars(select(AdminMember).where(AdminMember.email_index == index)).one()
        return self.envelope.open(member.email_ct, context=member_context(member.id)).decode()

    def _session_row(self, session: Session, token: str | None) -> AdminSession | None:
        if not token:
            return None
        row = session.scalars(
            select(AdminSession).where(AdminSession.token_hash == _hash(token))
        ).one_or_none()
        if row is None or row.revoked_at is not None or row.expires_at <= self.clock():
            return None
        if row.email_index not in self._allowed_indexes(session):
            return None
        return row

    def current(self, session: Session, token: str | None) -> Admin | None:
        """The signed-in admin for a session cookie, if still valid and still allowed."""
        row = self._session_row(session, token)
        if row is None:
            return None
        now = self.clock()
        if row.last_seen_at is None or now - row.last_seen_at > dt.timedelta(minutes=5):
            row.last_seen_at = now
        email = self.envelope.open(row.email_ct, context=session_context(row.id)).decode()
        return Admin(session_id=row.id, email=email, owner=self.is_owner(email))

    def sign_out(self, session: Session, token: str | None) -> None:
        if not token:
            return
        row = session.scalars(
            select(AdminSession).where(AdminSession.token_hash == _hash(token))
        ).one_or_none()
        if row is not None and row.revoked_at is None:
            row.revoked_at = self.clock()
            session.add(AuditLog(actor=f"admin:{str(row.id)[:8]}", action="admin_signed_out"))

    # ------------------------------------------------------------------ people and devices

    def invite(self, session: Session, by: Admin, email: str) -> Invite:
        """Give ``email`` access (owners only; the caller checks) and make a sign-in link for
        the owner to send. Valid for a week, single use. Inviting someone again makes a new
        link; inviting a removed person gives them access again."""
        email = email.strip()
        index = self.indexer.email(email)
        now = self.clock()
        if index not in self._owner_indexes():
            member = session.scalars(
                select(AdminMember).where(AdminMember.email_index == index)
            ).one_or_none()
            if member is None:
                member_id = uuid.uuid4()
                session.add(
                    AdminMember(
                        id=member_id,
                        email_index=index,
                        email_ct=self.envelope.seal(
                            email.encode(), context=member_context(member_id)
                        ),
                        added_at=now,
                    )
                )
                session.flush()
            elif member.removed_at is not None:
                member.removed_at = None
                member.added_at = now
        link_id, token = self._new_link(session, email, to_send=False, valid=INVITE_VALID)
        session.add(AuditLog(actor=f"admin:{str(by.session_id)[:8]}", action="admin_invited"))
        return Invite(url=self.link_url(link_id, token), expires_at=now + INVITE_VALID)

    def remove(self, session: Session, by: Admin, member_id: uuid.UUID) -> bool:
        """Take away someone's access and sign out all their devices (owners only)."""
        member = session.get(AdminMember, member_id)
        if member is None or member.removed_at is not None:
            return False
        now = self.clock()
        member.removed_at = now
        for row in session.scalars(
            select(AdminSession).where(
                AdminSession.email_index == member.email_index, AdminSession.revoked_at.is_(None)
            )
        ):
            row.revoked_at = now
        session.add(AuditLog(actor=f"admin:{str(by.session_id)[:8]}", action="admin_removed"))
        return True

    def sign_out_device(self, session: Session, by: Admin, session_id: uuid.UUID) -> bool:
        """End one signed-in device: an owner may end any, others only their own."""
        row = session.get(AdminSession, session_id)
        if row is None or row.revoked_at is not None:
            return False
        if not by.owner and row.email_index != self.indexer.email(by.email):
            return False
        row.revoked_at = self.clock()
        session.add(
            AuditLog(actor=f"admin:{str(by.session_id)[:8]}", action="admin_device_signed_out")
        )
        return True

    def people(self, session: Session, by: Admin) -> tuple[Person, ...]:
        """Everyone with access and their signed-in devices (others see only themselves)."""
        now = self.clock()
        live = session.scalars(
            select(AdminSession)
            .where(AdminSession.revoked_at.is_(None), AdminSession.expires_at > now)
            .order_by(AdminSession.created_at.desc())
        ).all()

        def devices(index: bytes) -> tuple[Device, ...]:
            return tuple(
                Device(
                    session_id=r.id,
                    device=r.device,
                    trusted=r.trusted,
                    signed_in_at=r.created_at,
                    last_seen_at=r.last_seen_at,
                    expires_at=r.expires_at,
                    current=r.id == by.session_id,
                )
                for r in live
                if r.email_index == index
            )

        everyone = [
            Person(None, a, True, None, devices(self.indexer.email(a))) for a in sorted(self.admins)
        ]
        for m in sorted(self._members(session), key=lambda m: m.added_at):
            email = self.envelope.open(m.email_ct, context=member_context(m.id)).decode()
            everyone.append(Person(m.id, email, False, m.added_at, devices(m.email_index)))
        if not by.owner:
            everyone = [
                p for p in everyone if normalise_email(p.email) == normalise_email(by.email)
            ]
        return tuple(everyone)
