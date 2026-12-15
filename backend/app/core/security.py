"""JWT tokens and OTP hashing."""

import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings
from app.core.errors import unauthorized
from app.models import User

ALGO = "HS256"


def utcnow() -> datetime:
    return datetime.now(UTC)


def generate_otp() -> str:
    s = get_settings()
    return s.demo_otp if s.demo_mode else f"{secrets.randbelow(10**6):06d}"


def hash_otp(mobile_hash: str, otp: str) -> str:
    key = get_settings().jwt_secret.encode()
    return hmac.new(key, f"{mobile_hash}:{otp}".encode(), hashlib.sha256).hexdigest()


def _encode(payload: dict) -> str:
    return jwt.encode(payload, get_settings().jwt_secret, algorithm=ALGO)


def create_access_token(user: User) -> str:
    s = get_settings()
    return _encode({
        "sub": str(user.id), "role": user.role.value, "tv": user.token_version, "type": "access",
        "exp": utcnow() + timedelta(minutes=s.jwt_access_minutes),
    })


def create_refresh_token(user: User) -> str:
    s = get_settings()
    return _encode({
        "sub": str(user.id), "tv": user.token_version, "type": "refresh",
        "jti": secrets.token_hex(8), "exp": utcnow() + timedelta(days=s.jwt_refresh_days),
    })


def decode_token(token: str, expected_type: str) -> tuple[uuid.UUID, int]:
    """Returns (user_id, token_version) or raises 401."""
    try:
        p = jwt.decode(token, get_settings().jwt_secret, algorithms=[ALGO])
        if p.get("type") != expected_type:
            raise unauthorized()
        return uuid.UUID(p["sub"]), int(p["tv"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized() from None
