"""Delivery of reports: email now (WhatsApp later)."""

from jyotish_server.delivery.email import (
    Attachment,
    Email,
    EmailRefusedError,
    EmailSender,
    MailpitSender,
    MailSettings,
    MemorySender,
    ProviderSender,
)

__all__ = [
    "Attachment",
    "Email",
    "EmailRefusedError",
    "EmailSender",
    "MailSettings",
    "MailpitSender",
    "MemorySender",
    "ProviderSender",
]
