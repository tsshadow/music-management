"""Random ids, PINs and secrets of a jam, and their hashes.

Everything comes from `secrets`. The server keeps only the SHA-256 of a QR token or a guest
secret, so a database dump does not let anyone join a jam or act as a guest.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import string

BASE62 = string.digits + string.ascii_letters
ID_LENGTH = 22
PIN_LENGTH = 6
#: 128 bits for the QR token, 256 bits for a guest secret.
TOKEN_BYTES = 16
SECRET_BYTES = 32


def new_id() -> str:
    """A 22-character base62 id (about 131 bits), for a jam or a guest."""
    return ''.join(secrets.choice(BASE62) for _ in range(ID_LENGTH))


def new_pin() -> str:
    """Six random digits."""
    return ''.join(secrets.choice(string.digits) for _ in range(PIN_LENGTH))


def new_token() -> str:
    """The 128-bit token in the QR code, URL-safe."""
    return secrets.token_urlsafe(TOKEN_BYTES)


def new_secret() -> str:
    """A guest's 256-bit secret, URL-safe. It never has a '.', so it can follow the guest id."""
    return secrets.token_urlsafe(SECRET_BYTES)


def digest(value: str) -> bytes:
    """SHA-256 of `value`, the form the database keeps."""
    return hashlib.sha256(value.encode('utf-8')).digest()


def matches(value: str, stored: bytes | None) -> bool:
    """Whether `value` hashes to `stored`, compared in constant time."""
    if not stored:
        return False
    return hmac.compare_digest(digest(value), bytes(stored))


def is_id(value: str) -> bool:
    """Whether `value` has the shape of a jam or guest id."""
    return len(value) == ID_LENGTH and all(c in BASE62 for c in value)


def is_pin(value: str) -> bool:
    """Whether `value` is six digits."""
    return len(value) == PIN_LENGTH and value.isdigit()


def split_guest_credential(value: str | None) -> tuple[str, str] | None:
    """`(guest_id, secret)` from `<guest_id>.<secret>`, or None when the shape is wrong."""
    if not value or '.' not in value:
        return None
    guest_id, secret = value.split('.', 1)
    if not is_id(guest_id) or not secret:
        return None
    return guest_id, secret
