"""
Pydantic schemas for the User model.

These are the API-facing shapes. They never touch the ORM directly —
conversion happens via `model_validate(orm_object)`.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserRead(BaseModel):
    """
    Public representation of a user.

    Never includes `password_hash`. Used in responses only.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="User UUID (string form).")
    phone: str = Field(..., description="Phone number in E.164-ish Nigerian format (234...).")
    email: str | None = Field(default=None, description="Optional email address.")
    full_name: str = Field(..., description="Full display name.")
    role: str = Field(..., description="One of: buyer, rider, admin.")
    profile_photo: str | None = Field(default=None, description="URL to profile photo.")
    is_verified: bool = Field(..., description="Whether identity has been verified.")
    is_active: bool = Field(..., description="Whether the account can log in.")
    created_at: datetime = Field(..., description="Account creation timestamp (UTC).")