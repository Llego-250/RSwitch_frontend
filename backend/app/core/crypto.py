"""AES-256-GCM encryption for stored secrets (SRS §10.2, §17.2)."""

import base64
import binascii
import hashlib
import logging
import os
from functools import lru_cache

from cryptography.exceptions import InvalidTag
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.config import settings

log = logging.getLogger("rdip.crypto")

PREFIX = "v2:"
NONCE_BYTES = 12
_CONTEXT = b"rdip/field-encryption/v2"


def _secret() -> str:
    return settings.encryption_key or settings.jwt_secret


@lru_cache(maxsize=4)
def _cipher(secret: str) -> AESGCM:
    key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=_CONTEXT).derive(secret.encode())
    return AESGCM(key)


def is_legacy(token: str) -> bool:
    return bool(token) and not token.startswith(PREFIX)


def _decrypt_legacy(token: str) -> str:
    """Values written by the earlier Fernet (AES-128-CBC) scheme."""
    key = base64.urlsafe_b64encode(hashlib.sha256(_secret().encode()).digest())
    return Fernet(key).decrypt(token.encode()).decode()


def encrypt(value: str) -> str:
    if not value:
        return ""
    nonce = os.urandom(NONCE_BYTES)
    sealed = _cipher(_secret()).encrypt(nonce, value.encode(), _CONTEXT)
    return PREFIX + base64.urlsafe_b64encode(nonce + sealed).decode()


def decrypt(token: str) -> str:
    """Returns "" when the value is unreadable or altered."""
    if not token:
        return ""
    try:
        if is_legacy(token):
            return _decrypt_legacy(token)
        raw = base64.urlsafe_b64decode(token[len(PREFIX):])
        return _cipher(_secret()).decrypt(raw[:NONCE_BYTES], raw[NONCE_BYTES:], _CONTEXT).decode()
    except (InvalidTag, InvalidToken, binascii.Error, ValueError):
        log.warning("A stored secret could not be decrypted: wrong key or altered value")
        return ""


def mask(value: str, visible: int = 4) -> str:
    """For display: keep only the last few characters."""
    if not value:
        return ""
    return "•" * max(4, len(value) - visible) + value[-visible:]
