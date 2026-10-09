"""
Security utilities — password hashing and JWT creation/verification.

This module has no dependency on the database or FastAPI. It only knows
about hashing and tokens. Anything HTTP-related lives in the API layer.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Final

import bcrypt
import jwt

from app.config import get_settings

# ---------- Constants ----------

_BCRYPT_ROUNDS: Final[int] = 12
_JWT_ALGORITHM: Final[str] = "HS256"
_JWT_TYPE_ACCESS: Final[str] = "access"
_CLAIM_SUBJECT: Final[str] = "sub"
_CLAIM_ISSUED_AT: Final[str] = "iat"
_CLAIM_EXPIRES_AT: Final[str] = "exp"
_CLAIM_TYPE: Final[str] = "type"


# ---------- Password hashing ----------

def hash_password(password: str) -> str:
    """
    Hash a plaintext password using bcrypt.

    Args:
        password: The plaintext password to hash.

    Returns:
        A bcrypt hash as a UTF-8 string, safe to store in the database.
    """
    salt: bytes = bcrypt.gensalt(rounds=_BCRYPT_ROUNDS)
    hashed: bytes = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """
    Verify a plaintext password against a stored bcrypt hash.

    Args:
        plain_password: The password supplied by the user.
        password_hash: The hash stored in the database.

    Returns:
        True if the password matches, False otherwise (including on
        malformed hashes — we never raise here so callers can treat
        any failure as "invalid credentials").
    """
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


# ---------- JWT ----------

def create_access_token(
    subject: str,
    extra_claims: dict[str, Any] | None = None,
    expires_minutes: int | None = None,
) -> str:
    """
    Create a signed JWT access token.

    Args:
        subject: The user id this token belongs to. Stored under the `sub` claim.
        extra_claims: Additional claims to include (e.g. `{"role": "rider"}`).
        expires_minutes: Override the configured expiry. Falls back to
            `settings.ACCESS_TOKEN_EXPIRE_MINUTES` when None.

    Returns:
        The encoded JWT as a string.
    """
    settings = get_settings()
    expiry_minutes: int = (
        expires_minutes
        if expires_minutes is not None
        else settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    issued_at: datetime = datetime.now(timezone.utc)
    expires_at: datetime = issued_at + timedelta(minutes=expiry_minutes)

    payload: dict[str, Any] = {
        _CLAIM_SUBJECT: subject,
        _CLAIM_ISSUED_AT: issued_at,
        _CLAIM_EXPIRES_AT: expires_at,
        _CLAIM_TYPE: _JWT_TYPE_ACCESS,
    }
    if extra_claims:
        payload.update(extra_claims)

    token: str = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=_JWT_ALGORITHM,
    )
    return token


def decode_token(token: str) -> dict[str, Any]:
    """
    Decode and validate a signed JWT.

    Args:
        token: The encoded JWT string.

    Returns:
        The decoded payload as a dictionary.

    Raises:
        jwt.ExpiredSignatureError: If the token has expired.
        jwt.InvalidTokenError: If the signature or format is invalid.
            Callers (typically the API dependency) translate these into
            HTTP 401 responses.
    """
    settings = get_settings()
    payload: dict[str, Any] = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[_JWT_ALGORITHM],
    )
    return payload