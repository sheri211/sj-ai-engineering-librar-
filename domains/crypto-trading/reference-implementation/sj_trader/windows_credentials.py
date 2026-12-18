"""Windows Credential Manager adapter for Nobitex API key material.

This stores secrets in the current Windows user's credential vault. It does not
perform network requests, create API keys, or grant exchange permissions.
"""
from __future__ import annotations

import json
import sys


class CredentialStoreError(RuntimeError):
    pass


_TARGET = "SJTrader/Nobitex/production"


def _win32cred():
    if sys.platform != "win32":
        raise CredentialStoreError("Windows Credential Manager is available only on Windows")
    try:
        import win32cred
    except ImportError as exc:
        raise CredentialStoreError("pywin32 is required for Windows Credential Manager") from exc
    return win32cred


def save_api_key(public_key: str, private_key: str) -> None:
    if not public_key or not private_key:
        raise CredentialStoreError("public and private API key values are required")
    if len(public_key) > 512 or len(private_key) > 4096:
        raise CredentialStoreError("API key material exceeds accepted length")
    payload = json.dumps(
        {"public_key": public_key, "private_key": private_key},
        separators=(",", ":"), ensure_ascii=True,
    ).encode("utf-8")
    cred = _win32cred()
    record = {
        "Type": cred.CRED_TYPE_GENERIC,
        "TargetName": _TARGET,
        "UserName": public_key,
        "CredentialBlob": payload,
        "Persist": cred.CRED_PERSIST_LOCAL_MACHINE,
        "Comment": "SJ Trader Nobitex API key; never commit or log this credential",
    }
    try:
        cred.CredWrite(record, 0)
    except Exception as exc:
        raise CredentialStoreError("could not write Windows Credential Manager entry") from exc


def load_api_key() -> tuple[str, str] | None:
    cred = _win32cred()
    try:
        item = cred.CredRead(_TARGET, cred.CRED_TYPE_GENERIC, 0)
    except Exception as exc:
        # Windows error 1168: element not found.
        if getattr(exc, "winerror", None) == 1168:
            return None
        raise CredentialStoreError("could not read Windows Credential Manager entry") from exc
    try:
        payload = json.loads(bytes(item["CredentialBlob"]).decode("utf-8"))
        public_key, private_key = payload["public_key"], payload["private_key"]
        if not isinstance(public_key, str) or not isinstance(private_key, str):
            raise ValueError("invalid credential fields")
        if not public_key or not private_key:
            raise ValueError("empty credential fields")
        return public_key, private_key
    except Exception as exc:
        raise CredentialStoreError("stored Nobitex credential is malformed") from exc


def delete_api_key() -> None:
    cred = _win32cred()
    try:
        cred.CredDelete(_TARGET, cred.CRED_TYPE_GENERIC, 0)
    except Exception as exc:
        if getattr(exc, "winerror", None) == 1168:
            return
        raise CredentialStoreError("could not delete Windows Credential Manager entry") from exc
