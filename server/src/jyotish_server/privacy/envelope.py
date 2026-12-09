"""Envelope encryption with AES-256-GCM.

Every record gets its own random data key (DEK). The data is encrypted with the DEK; the DEK is
encrypted ("wrapped") with the active key encryption key (KEK). Rotating a KEK therefore only
re-wraps the 32-byte DEK (:meth:`Envelope.rewrap`), never the data.

``context`` is authenticated but not stored: e.g. ``"order_subject:<order id>"``. Decrypting with a
different context fails, so a ciphertext copied onto another row cannot be read there.

Blob layout (all lengths fixed except the key id)::

    b"J1" | len(key_id):1 | key_id | wrap_nonce:12 | wrapped_dek:48 | nonce:12 | ciphertext+tag
"""

import json
import secrets
from typing import Any, Final

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from jyotish_server.privacy.keys import KEY_BYTES, KeyRing

MAGIC: Final = b"J1"
NONCE_BYTES: Final = 12
WRAPPED_DEK_BYTES: Final = KEY_BYTES + 16  # + GCM tag


class DecryptionError(ValueError):
    """The blob is damaged, belongs to another context, or its key is not in the ring."""


def _wrap_aad(key_id: str, context: str) -> bytes:
    """The wrapped DEK is bound to its key id and to the record's context."""
    return b"|".join((MAGIC, b"dek", key_id.encode(), context.encode()))


def _data_aad(context: str) -> bytes:
    """The data is bound to the record's context (not the key id, so rotation never touches it)."""
    return b"|".join((MAGIC, b"data", context.encode()))


def _assemble(key_id: str, wrap_nonce: bytes, wrapped: bytes, nonce: bytes, body: bytes) -> bytes:
    kid = key_id.encode()
    return MAGIC + bytes([len(kid)]) + kid + wrap_nonce + wrapped + nonce + body


class Envelope:
    def __init__(self, ring: KeyRing) -> None:
        self._ring = ring

    def seal(self, plaintext: bytes, *, context: str) -> bytes:
        key_id, kek = self._ring.active
        dek = AESGCM.generate_key(bit_length=256)
        wrap_nonce, nonce = secrets.token_bytes(NONCE_BYTES), secrets.token_bytes(NONCE_BYTES)
        wrapped = AESGCM(kek).encrypt(wrap_nonce, dek, _wrap_aad(key_id, context))
        body = AESGCM(dek).encrypt(nonce, plaintext, _data_aad(context))
        return _assemble(key_id, wrap_nonce, wrapped, nonce, body)

    def _parse(self, blob: bytes) -> tuple[str, bytes, bytes, bytes, bytes]:
        if not blob.startswith(MAGIC) or len(blob) < len(MAGIC) + 1:
            raise DecryptionError("not an encrypted blob")
        n = blob[len(MAGIC)]
        pos = len(MAGIC) + 1
        key_id = blob[pos : pos + n].decode(errors="replace")
        pos += n
        wrap_nonce = blob[pos : pos + NONCE_BYTES]
        pos += NONCE_BYTES
        wrapped = blob[pos : pos + WRAPPED_DEK_BYTES]
        pos += WRAPPED_DEK_BYTES
        nonce = blob[pos : pos + NONCE_BYTES]
        body = blob[pos + NONCE_BYTES :]
        if len(nonce) != NONCE_BYTES or not body:
            raise DecryptionError("encrypted blob is truncated")
        return key_id, wrap_nonce, wrapped, nonce, body

    def _unwrap(self, key_id: str, wrap_nonce: bytes, wrapped: bytes, context: str) -> bytes:
        kek = self._ring.keys.get(key_id)
        if kek is None:
            raise DecryptionError("encryption key for this blob is not configured")
        try:
            return AESGCM(kek).decrypt(wrap_nonce, wrapped, _wrap_aad(key_id, context))
        except InvalidTag as exc:
            raise DecryptionError("cannot decrypt: wrong context or damaged data") from exc

    def open(self, blob: bytes, *, context: str) -> bytes:
        key_id, wrap_nonce, wrapped, nonce, body = self._parse(blob)
        dek = self._unwrap(key_id, wrap_nonce, wrapped, context)
        try:
            return AESGCM(dek).decrypt(nonce, body, _data_aad(context))
        except InvalidTag as exc:
            raise DecryptionError("cannot decrypt: wrong context or damaged data") from exc

    def key_id(self, blob: bytes) -> str:
        """Which KEK wrapped this blob (to find data that still needs re-wrapping)."""
        return self._parse(blob)[0]

    def rewrap(self, blob: bytes, *, context: str) -> bytes:
        """Re-wrap the record's DEK with the active KEK; the data ciphertext is kept as is."""
        old_id, wrap_nonce, wrapped, nonce, body = self._parse(blob)
        key_id, kek = self._ring.active
        if key_id == old_id:
            return blob
        dek = self._unwrap(old_id, wrap_nonce, wrapped, context)
        new_nonce = secrets.token_bytes(NONCE_BYTES)
        new_wrapped = AESGCM(kek).encrypt(new_nonce, dek, _wrap_aad(key_id, context))
        return _assemble(key_id, new_nonce, new_wrapped, nonce, body)

    def seal_json(self, value: Any, *, context: str) -> bytes:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        return self.seal(text.encode(), context=context)

    def open_json(self, blob: bytes, *, context: str) -> Any:
        return json.loads(self.open(blob, context=context))
