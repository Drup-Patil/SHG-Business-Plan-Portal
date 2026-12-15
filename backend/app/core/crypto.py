"""App-level column encryption for personal fields (mobile numbers, bank accounts).

- Values are encrypted with Fernet (AES-128-CBC + HMAC) using FIELD_ENCRYPTION_KEY.
- Encrypted values cannot be searched, so mobiles also get a keyed hash (blind index)
  used for login lookup and uniqueness.
"""

import hashlib
import hmac
from functools import lru_cache

from cryptography.fernet import Fernet
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

from app.core.config import get_settings


@lru_cache
def _fernet() -> Fernet:
    key = get_settings().field_encryption_key
    if not key:
        raise RuntimeError("FIELD_ENCRYPTION_KEY is not set (see .env.example)")
    return Fernet(key.encode())


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt(token: str) -> str:
    return _fernet().decrypt(token.encode()).decode()


def normalize_mobile(mobile: str) -> str:
    """Keep the last 10 digits: '+91 98765-43210' -> '9876543210'."""
    digits = "".join(c for c in mobile if c.isdigit())
    return digits[-10:]


def hash_mobile(mobile: str) -> str:
    key = get_settings().field_encryption_key.encode() + b":mobile-index"
    return hmac.new(key, normalize_mobile(mobile).encode(), hashlib.sha256).hexdigest()


def mask_account(account: str) -> str:
    """'123456789012' -> 'XXXXXXXX9012'"""
    return "X" * max(len(account) - 4, 0) + account[-4:]


class EncryptedString(TypeDecorator):
    """Stores str encrypted at rest; reads back plain str."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else encrypt(value)

    def process_result_value(self, value, dialect):
        return None if value is None else decrypt(value)
