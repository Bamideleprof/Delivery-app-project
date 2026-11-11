"""
Pydantic schemas for authentication endpoints.

Handles phone normalization so all downstream code sees a single
canonical format: digits only, starting with country code (234).
"""

import re
from typing import Final
from pydantic import BaseModel, EmailStr, Field, field_validator

# ✅ Import from the shared constants file to break the circular import
from .constants import PASSWORD_REGEX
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
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    phone: str | None = None # 👈 Make phone optional
    password: str
    role: str = "buyer"

    @field_validator("password")
    @classmethod
    def validate_password(cls, v):
        if not re.match(PASSWORD_REGEX, v):
            raise ValueError(
                "Password must be at least 8 characters long, and include an uppercase letter, a number, and a special character."
            )
        return v

class LoginRequest(BaseModel):
    # This replaces 'phone'. It accepts either the email or the phone number.
    identifier: str = Field(..., description="Email address or Phone number")
    password: str

# ---------- Responses ----------

class TokenResponse(BaseModel):
    """Response for successful signup or login."""

    access_token: str = Field(..., description="Signed JWT access token.")
    token_type: str = Field(default="bearer", description="OAuth2 token type.")
    user: UserRead = Field(..., description="The authenticated user.")
    wallet: WalletRead = Field(..., description="The user's wallet.")
    
    
class ForgotPasswordRequest(BaseModel):
    # identifier: str  # Email or number
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    # identifier: str
    email: EmailStr
    otp: str
    new_password: str