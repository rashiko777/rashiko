"""Blind index: a keyed fingerprint (HMAC-SHA256) of a normalised value, for exact-match lookup.

Used to find every order of an email address (deletion requests) without decrypting anything. A
plain hash of an email can be reversed by guessing; an HMAC cannot without the secret key, which is
kept separate from the encryption keys.
"""

import hashlib
import hmac
import re
import unicodedata


def normalise_email(email: str) -> str:
    """Case- and whitespace-insensitive; Unicode NFKC. (No provider-specific rules such as dots.)"""
    return unicodedata.normalize("NFKC", email).strip().casefold()


def normalise_phone(phone: str) -> str:
    """Digits only, keeping a leading '+' (expects international format, e.g. +91 98765 43210)."""
    text = unicodedata.normalize("NFKC", phone).strip()
    digits = re.sub(r"\D", "", text)
    return ("+" if text.startswith("+") else "") + digits


class BlindIndexer:
    def __init__(self, key: bytes) -> None:
        self._key = key

    def __repr__(self) -> str:
        return "BlindIndexer(key=<hidden>)"

    def _digest(self, kind: str, value: str) -> bytes:
        message = f"{kind}:{value}".encode()
        return hmac.new(self._key, message, hashlib.sha256).digest()

    def token(self, kind: str, value: str) -> bytes:
        """A keyed fingerprint of any value (e.g. a client address for rate limits)."""
        return self._digest(kind, value)

    def email(self, email: str) -> bytes:
        return self._digest("email", normalise_email(email))

    def phone(self, phone: str) -> bytes:
        return self._digest("phone", normalise_phone(phone))
