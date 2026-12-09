"""Sending email (ADR-0012: no real email outside production unless explicitly requested).

Backends (``MAIL_BACKEND``):

* ``memory``   keeps messages in a list — tests.
* ``mailpit``  SMTP to the local Mailpit catcher only; refuses any other host — development.
* ``provider`` the real email service over SMTP with TLS (Amazon SES, Zoho ZeptoMail, Postmark…).
  Outside production it refuses to start unless ``MAIL_ALLOW_REAL_SEND=true``, then sends only to
  addresses in ``MAIL_TEST_RECIPIENTS`` and at most one message per process.
* ``log``      no email service (the free site): admin sign-in links go to the server log, every
  other email is dropped.
"""

import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import make_msgid
from typing import Protocol

import structlog

LOCAL_SMTP_HOSTS = frozenset({"127.0.0.1", "localhost", "::1", "mailpit"})


log = structlog.get_logger()


@dataclass(frozen=True)
class MailSettings:
    """Non-secret mail settings used when composing customer emails."""

    sender_address: str
    brand: str
    public_base_url: str
    daily_limit: int | None
    """None = no cap (development); production sets MAIL_DAILY_LIMIT."""


class EmailRefusedError(RuntimeError):
    """The safety rules forbid this message (never retried successfully: a configuration issue)."""


@dataclass(frozen=True)
class Attachment:
    filename: str
    content: bytes
    mime_type: str = "application/pdf"


@dataclass(frozen=True)
class Email:
    to: str
    subject: str
    text: str
    html: str | None = None
    attachments: tuple[Attachment, ...] = ()
    message_id_domain: str = "jyotish.local"


class EmailSender(Protocol):
    name: str

    def send(self, email: Email, sender: str) -> str:
        """Send and return the Message-ID."""
        ...


def build_message(email: Email, sender: str) -> EmailMessage:
    message = EmailMessage()
    message["From"] = sender
    message["To"] = email.to
    message["Subject"] = email.subject
    message["Message-ID"] = make_msgid(domain=email.message_id_domain)
    message.set_content(email.text)
    if email.html is not None:
        message.add_alternative(email.html, subtype="html")
    for attachment in email.attachments:
        maintype, subtype = attachment.mime_type.split("/", 1)
        message.add_attachment(
            attachment.content, maintype=maintype, subtype=subtype, filename=attachment.filename
        )
    return message


@dataclass
class MemorySender:
    name: str = "memory"
    sent: list[EmailMessage] = field(default_factory=list)

    def send(self, email: Email, sender: str) -> str:
        message = build_message(email, sender)
        self.sent.append(message)
        return str(message["Message-ID"])


class LogSender:
    """No email provider (the free site downloads reports instead of emailing them). Email to an
    allowed address (the Rule Studio admins: their sign-in links) is written to the server log,
    which only the operator can read; any other email is dropped, with no content logged."""

    name = "log"

    def __init__(self, allowed: frozenset[str]) -> None:
        self._allowed = frozenset(a.lower() for a in allowed)

    def send(self, email: Email, sender: str) -> str:
        message = build_message(email, sender)
        if email.to.lower() in self._allowed:
            log.warning("email_logged", to=email.to, subject=email.subject, text=email.text)
        else:
            log.info("email_dropped", subject=email.subject)
        return str(message["Message-ID"])


class MailpitSender:
    """Plain SMTP to the local Mailpit; any non-local host is refused."""

    name = "mailpit"

    def __init__(self, host: str = "127.0.0.1", port: int = 1025) -> None:
        if host not in LOCAL_SMTP_HOSTS:
            raise EmailRefusedError(f"mailpit backend only talks to a local catcher, not {host!r}")
        self._host, self._port = host, port

    def send(self, email: Email, sender: str) -> str:
        message = build_message(email, sender)
        with smtplib.SMTP(self._host, self._port, timeout=15) as smtp:
            smtp.send_message(message)
        return str(message["Message-ID"])


class ProviderSender:
    """The real email service (SMTP + STARTTLS + login), with the ADR-0012 guard."""

    name = "provider"

    def __init__(
        self,
        *,
        host: str,
        port: int,
        username: str,
        password: str,
        production: bool,
        allow_real_send: bool = False,
        test_recipients: frozenset[str] = frozenset(),
    ) -> None:
        if not production and not allow_real_send:
            raise EmailRefusedError(
                "real email is disabled outside production (set MAIL_ALLOW_REAL_SEND=true and "
                "MAIL_TEST_RECIPIENTS only for an explicitly requested test)"
            )
        if not production and not test_recipients:
            raise EmailRefusedError("MAIL_TEST_RECIPIENTS is required outside production")
        self._host, self._port = host, port
        self._username, self._password = username, password
        self._production = production
        self._recipients = frozenset(r.casefold() for r in test_recipients)
        self._sent_outside_production = 0

    def __repr__(self) -> str:
        return f"ProviderSender(host={self._host!r}, password=<hidden>)"

    def _check(self, to: str) -> None:
        if self._production:
            return
        if to.casefold() not in self._recipients:
            raise EmailRefusedError("recipient is not in MAIL_TEST_RECIPIENTS")
        if self._sent_outside_production >= 1:
            raise EmailRefusedError("only one real email per run outside production")

    def send(self, email: Email, sender: str) -> str:
        self._check(email.to)
        message = build_message(email, sender)
        context = ssl.create_default_context()
        with smtplib.SMTP(self._host, self._port, timeout=30) as smtp:
            smtp.starttls(context=context)
            smtp.login(self._username, self._password)
            smtp.send_message(message)
        if not self._production:
            self._sent_outside_production += 1
        return str(message["Message-ID"])
