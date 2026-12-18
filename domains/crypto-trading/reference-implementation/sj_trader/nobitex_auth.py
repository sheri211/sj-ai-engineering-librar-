"""Nobitex Ed25519 API-key request signing primitives.

This module only creates authentication headers. It does not send requests and
does not enable trading. Private-key serialization must match the key material
issued by Nobitex; this implementation accepts URL-safe base64 of a 32-byte
Ed25519 seed and fails closed for other encodings.
"""
from __future__ import annotations

import base64
import binascii
import re
import time
from dataclasses import dataclass

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


class NobitexAuthenticationError(ValueError):
    """Invalid key material or request-signing input."""


@dataclass(frozen=True)
class NobitexAuthHeaders:
    key: str
    signature: str
    timestamp: str

    def as_dict(self) -> dict[str, str]:
        return {
            "Nobitex-Key": self.key,
            "Nobitex-Signature": self.signature,
            "Nobitex-Timestamp": self.timestamp,
        }


def decode_private_seed(encoded: str) -> bytes:
    if not isinstance(encoded, str) or not encoded or len(encoded) > 512:
        raise NobitexAuthenticationError("private key is empty or too long")
    if not re.fullmatch(r"[A-Za-z0-9_=-]+", encoded):
        raise NobitexAuthenticationError("private key must be URL-safe base64")
    try:
        padded = encoded + "=" * ((4 - len(encoded) % 4) % 4)
        seed = base64.urlsafe_b64decode(padded.encode("ascii"))
    except (ValueError, binascii.Error, UnicodeEncodeError) as exc:
        raise NobitexAuthenticationError("private key base64 is invalid") from exc
    if len(seed) != 32:
        raise NobitexAuthenticationError(
            "expected a 32-byte Ed25519 private seed; key format not recognized"
        )
    return seed


def sign_request(
    public_key: str,
    private_key_encoded: str,
    method: str,
    full_path: str,
    raw_body: bytes = b"",
    *,
    timestamp_seconds: int | None = None,
) -> NobitexAuthHeaders:
    if not isinstance(public_key, str) or not public_key or len(public_key) > 512:
        raise NobitexAuthenticationError("public API key is invalid")
    method = str(method).upper()
    if method not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
        raise NobitexAuthenticationError("unsupported HTTP method")
    if not isinstance(full_path, str) or not full_path.startswith("/") or "://" in full_path:
        raise NobitexAuthenticationError("full_path must be an absolute path including query")
    if any(ord(ch) < 32 for ch in full_path):
        raise NobitexAuthenticationError("full_path contains control characters")
    if not isinstance(raw_body, bytes):
        raise NobitexAuthenticationError("raw_body must be bytes")
    timestamp = int(time.time()) if timestamp_seconds is None else timestamp_seconds
    if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp <= 0:
        raise NobitexAuthenticationError("timestamp must be positive Unix seconds")

    message = str(timestamp).encode("ascii") + method.encode("ascii") + full_path.encode("utf-8") + raw_body
    seed = decode_private_seed(private_key_encoded)
    signature = Ed25519PrivateKey.from_private_bytes(seed).sign(message)
    encoded_signature = base64.urlsafe_b64encode(signature).decode("ascii").rstrip("=")
    return NobitexAuthHeaders(public_key, encoded_signature, str(timestamp))
