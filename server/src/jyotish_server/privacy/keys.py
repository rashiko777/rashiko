"""Key material: the encryption key ring (key encryption keys, KEKs) and the blind-index key.

Keys are 32 random bytes, written base64 in the environment:

    ENCRYPTION_KEYS=k2:<base64>,k1:<base64>   # every key that may still be needed to decrypt
    ENCRYPTION_ACTIVE_KEY=k2                  # the key new data is encrypted with
    BLIND_INDEX_KEY=<base64>                  # separate key for searchable fingerprints

Generate with ``make keys``. Key ids are short labels stored with each ciphertext so old data stays
readable after rotation.
"""

import base64
import binascii
import re
import secrets
from dataclasses import dataclass, field
from typing import Final

KEY_BYTES: Final = 32
_KEY_ID = re.compile(r"^[A-Za-z0-9_-]{1,32}$")


class KeyConfigError(ValueError):
    """Key material is missing or malformed (never includes the key itself in the message)."""


def decode_key(text: str, what: str) -> bytes:
    try:
        key = base64.b64decode(text.strip(), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise KeyConfigError(f"{what}: not valid base64") from exc
    if len(key) != KEY_BYTES:
        raise KeyConfigError(f"{what}: must decode to {KEY_BYTES} bytes, got {len(key)}")
    return key


def new_key() -> str:
    """A fresh random key, base64-encoded."""
    return base64.b64encode(secrets.token_bytes(KEY_BYTES)).decode()


@dataclass(frozen=True)
class KeyRing:
    """Key encryption keys by id, and which one encrypts new data."""

    keys: dict[str, bytes] = field(repr=False)
    active_id: str

    def __post_init__(self) -> None:
        if not self.keys:
            raise KeyConfigError("ENCRYPTION_KEYS: at least one key is required")
        for key_id in self.keys:
            if not _KEY_ID.match(key_id):
                raise KeyConfigError(f"ENCRYPTION_KEYS: invalid key id {key_id!r}")
        if self.active_id not in self.keys:
            raise KeyConfigError("ENCRYPTION_ACTIVE_KEY is not one of ENCRYPTION_KEYS")
        if len(set(self.keys.values())) != len(self.keys):
            raise KeyConfigError("ENCRYPTION_KEYS: the same key appears twice")

    @property
    def active(self) -> tuple[str, bytes]:
        return self.active_id, self.keys[self.active_id]

    @classmethod
    def parse(cls, keys: str, active_id: str) -> "KeyRing":
        """From ``"k2:<base64>,k1:<base64>"`` and an active id."""
        parsed: dict[str, bytes] = {}
        for item in filter(None, (part.strip() for part in keys.split(","))):
            key_id, sep, value = item.partition(":")
            if not sep:
                raise KeyConfigError("ENCRYPTION_KEYS: entries must look like id:base64")
            if key_id in parsed:
                raise KeyConfigError(f"ENCRYPTION_KEYS: duplicate key id {key_id!r}")
            parsed[key_id] = decode_key(value, f"ENCRYPTION_KEYS[{key_id}]")
        return cls(keys=parsed, active_id=active_id.strip())
