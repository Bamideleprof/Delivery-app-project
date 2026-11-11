"""
Pydantic schemas for the User model.
"""
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, field_validator
from uuid import UUID
import re
from .constants import PASSWORD_REGEX
from app.models.user import UserRole


# ---------- Core response models ----------

class UserRead(BaseModel):
    """The authenticated user returned by /auth/signup, /auth/login, and /users/me."""
    id: UUID                 # ✅ Strict UUID type
    full_name: str
    email: EmailStr | None = None
    phone: str | None = None
    role: UserRole           # ✅ Strict Enum type
    bvn: str | None = None
    nin: str | None = None
    bank_name: str | None = None
    account_number: str | None = None
    account_name: str | None = None
    profile_photo: str | None = None
    is_verified: bool = False
    is_active: bool = True
    created_at: datetime | None = None

    class Config:
        from_attributes = True


class UserProfileResponse(BaseModel):
    """Response for GET /users/me (legacy — UserRead is preferred)."""
    id: UUID
    full_name: str
    email: EmailStr | None = None
    phone: str | None = None
    role: UserRole
    bvn: str | None = None
    nin: str | None = None

    class Config:
        from_attributes = True


# ---------- Update schemas ----------

class UserUpdate(BaseModel):
    """
    Payload for PATCH /users/me — allows partial updates.
    All fields are optional; only the provided ones will be updated.
    """
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=10, max_length=15)
    bvn: str | None = Field(default=None, min_length=11, max_length=11)
    nin: str | None = Field(default=None, min_length=11, max_length=11)
    bank_name: str | None = Field(default=None, max_length=100)
    account_number: str | None = Field(default=None, min_length=10, max_length=10)
    account_name: str | None = Field(default=None, max_length=100)

    @field_validator("bvn", "nin")
    @classmethod
    def validate_digits(cls, v: str | None):
        if v is not None and not v.isdigit():
            raise ValueError("BVN and NIN must contain only digits")
        return v


class UpdatePasswordRequest(BaseModel):
    """Payload for PATCH /users/me/password."""
    current_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, v):
        if not re.match(PASSWORD_REGEX, v):
            raise ValueError(
                "Password must be at least 8 characters long, and include an uppercase letter, a number, and a special character."
            )
        return v