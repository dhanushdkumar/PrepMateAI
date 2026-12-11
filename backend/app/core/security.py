"""Password hashing and signed access-token helpers."""

from datetime import datetime, timedelta, timezone
import secrets
from uuid import uuid4

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings

password_hasher = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hasher.hash(secrets.token_urlsafe(32))


def hash_password(password: str) -> str:
    """Hash a plaintext password using the recommended Argon2 configuration."""
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its Argon2 hash."""
    return password_hasher.verify(password, password_hash)


def create_access_token(user_id: str, *, remember_me: bool = False) -> tuple[str, datetime]:
    """Create a signed access token and return it with its expiry timestamp."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    lifetime = (
        timedelta(days=settings.JWT_REMEMBER_ME_EXPIRE_DAYS)
        if remember_me
        else timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    expires_at = now + lifetime
    token = jwt.encode(
        {
            "sub": user_id,
            "iat": now,
            "exp": expires_at,
            "jti": str(uuid4()),
            "type": "access",
        },
        settings.jwt_signing_secret,
        algorithm="HS256",
    )
    return token, expires_at


def decode_access_token(token: str) -> str:
    """Validate an access token and return its subject user ID."""
    settings = get_settings()
    payload = jwt.decode(token, settings.jwt_signing_secret, algorithms=["HS256"])
    subject = payload.get("sub")
    if payload.get("type") != "access" or not isinstance(subject, str) or not subject:
        raise jwt.InvalidTokenError("Invalid access token.")
    return subject
