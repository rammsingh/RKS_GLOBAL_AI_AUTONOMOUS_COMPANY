"""Authentication, Argon2id password hashing, JWT, and CSRF helpers."""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
import jwt

from backend.core.config import get_settings

_ph = PasswordHasher()


def hash_password(plain_password: str) -> str:
    return _ph.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return _ph.verify(password_hash, plain_password)
    except VerifyMismatchError:
        return False


def create_access_token(
    subject: str,
    tenant_id: str,
    seats: list[str],
    permissions: list[str],
    expires_delta: timedelta | None = None,
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload: dict[str, Any] = {
        "sub": subject,
        "tenant_id": tenant_id,
        "seats": seats,
        "permissions": permissions,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_hex(12),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    return jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )


def generate_csrf_token(session_subject: str) -> str:
    settings = get_settings()
    nonce = secrets.token_hex(16)
    msg = f"{session_subject}:{nonce}".encode("utf-8")
    sig = hmac.new(settings.csrf_secret_key.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return f"{nonce}.{sig}"


def verify_csrf_token(session_subject: str, token: str) -> bool:
    if not token or "." not in token:
        return False
    nonce, provided_sig = token.split(".", 1)
    settings = get_settings()
    msg = f"{session_subject}:{nonce}".encode("utf-8")
    expected_sig = hmac.new(
        settings.csrf_secret_key.encode("utf-8"), msg, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(provided_sig, expected_sig)
