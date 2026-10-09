"""
Pydantic schemas for authentication endpoints.

Handles phone normalization so all downstream code sees a single
canonical format: digits only, starting with country code (234).
"""

from typing import Final

from pydantic import BaseModel, Field, field_validator

from app.schemas.user import UserRead
from app.schemas.wallet import WalletRead

# ---------- Constants ----------

_NIGERIAN_COUNTRY_CODE: Final[str] = "234"
_ALLOWED_SIGNUP_ROLES: Final[frozenset[str]] = frozenset({"buyer", "rider"})
_PHONE_MIN_DIGITS: Final[int] = 10
_PHONE_MAX_DIGITS: Final[int] = 15


def _normalize_nigerian_phone(raw: str) -> str:
    """
    Normalize a Nigerian phone number to digits-only, 234-prefixed format.

    Accepts: "08012345678", "+2348012345678", "234 801 234 5678", "0801-234-5678".
    Returns: "2348012345678".

    Raises:
        ValueError: If the number contains non-digits or is too short.
    """
    cleaned: str = raw.strip().replace(" ", "").replace("-", "")
    if cleaned.startswith("+"):
        cleaned = cleaned[1:]
    if cleaned.startswith("0"):
        cleaned = _NIGERIAN_COUNTRY_CODE + cleaned[1:]
    if not cleaned.isdigit() or len(cleaned) < _PHONE_MIN_DIGITS:
        raise ValueError("Invalid Nigerian phone number")
    return cleaned


# ---------- Requests ----------

class SignupRequest(BaseModel):
    """Payload for POST /auth/signup."""

    phone: str = Field(..., min_length=10, max_length=15, description="Nigerian phone number.")
    full_name: str = Field(..., min_length=2, max_length=150, description="Display name.")
    password: str = Field(..., min_length=8, max_length=128, description="Plaintext password (min 8 chars).")
    email: str | None = Field(default=None, max_length=255, description="Optional email.")
    role: str = Field(default="buyer", description="Either 'buyer' or 'rider'.")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return _normalize_nigerian_phone(value)

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: str) -> str:
        if value not in _ALLOWED_SIGNUP_ROLES:
            raise ValueError(
                f"Role must be one of: {sorted(_ALLOWED_SIGNUP_ROLES)}"
            )
        return value


class LoginRequest(BaseModel):
    """Payload for POST /auth/login."""

    phone: str = Field(..., min_length=10, max_length=15, description="Nigerian phone number.")
    password: str = Field(..., min_length=1, description="Plaintext password.")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return _normalize_nigerian_phone(value)


# ---------- Responses ----------

class TokenResponse(BaseModel):
    """Response for successful signup or login."""

    access_token: str = Field(..., description="Signed JWT access token.")
    token_type: str = Field(default="bearer", description="OAuth2 token type.")
    user: UserRead = Field(..., description="The authenticated user.")
    wallet: WalletRead = Field(..., description="The user's wallet.")