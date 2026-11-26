"""
Pydantic schemas for rider application, profile, and status endpoints.
"""

from datetime import datetime
from decimal import Decimal
from typing import Final

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


from app.models.rider_profile import ApprovalStatus, IDType

# ---------- Constants ----------

_PLATE_MIN_LENGTH: Final[int] = 4
_PLATE_MAX_LENGTH: Final[int] = 20
_NIN_LENGTH: Final[int] = 11
_URL_MAX_LENGTH: Final[int] = 500


# ---------- Requests ----------

class RiderApplyRequest(BaseModel):
    """
    Payload for POST /riders/apply.

    Submitted after the user has signed up with role='rider'.
    """

    id_type: IDType = Field(..., description="Type of identity document.")
    id_number: str = Field(..., min_length=5, max_length=50)
    id_photo_url: str = Field(..., max_length=_URL_MAX_LENGTH)
    selfie_url: str = Field(..., max_length=_URL_MAX_LENGTH)

    has_drivers_license: bool = Field(default=False)
    license_photo_url: str | None = Field(default=None, max_length=_URL_MAX_LENGTH)

    bike_plate_number: str = Field(
        ..., min_length=_PLATE_MIN_LENGTH, max_length=_PLATE_MAX_LENGTH
    )
    bike_photo_url: str = Field(..., max_length=_URL_MAX_LENGTH)
    bike_make_model: str | None = Field(default=None, max_length=100)

    @field_validator("id_number")
    @classmethod
    def validate_id_number(cls, value: str) -> str:
        cleaned: str = value.strip().replace(" ", "")
        if not cleaned.isalnum():
            raise ValueError("ID number must be alphanumeric.")
        return cleaned.upper()

    @field_validator("bike_plate_number")
    @classmethod
    def normalize_plate(cls, value: str) -> str:
        return value.strip().upper().replace(" ", "")

    @field_validator("license_photo_url")
    @classmethod
    def license_url_required_if_has_license(
        cls, value: str | None, info
    ) -> str | None:
        has_license: bool = info.data.get("has_drivers_license", False)
        if has_license and not value:
            raise ValueError(
                "license_photo_url is required when has_drivers_license is True."
            )
        return value


class LocationUpdateRequest(BaseModel):
    """Payload for PATCH /riders/location."""

    lat: Decimal = Field(..., ge=Decimal("-90"), le=Decimal("90"))
    lng: Decimal = Field(..., ge=Decimal("-180"), le=Decimal("180"))


class BankDetailsRequest(BaseModel):
    """Payload for POST /riders/bank-details."""

    bank_code: str = Field(..., min_length=3, max_length=10)
    bank_account_number: str = Field(..., min_length=10, max_length=10)
    account_name: str = Field(..., min_length=2, max_length=150)

    @field_validator("bank_account_number")
    @classmethod
    def digits_only(cls, value: str) -> str:
        cleaned: str = value.strip()
        if not cleaned.isdigit():
            raise ValueError("Bank account number must be 10 digits.")
        return cleaned

class BankVerifyRequest(BaseModel):
    """Payload for POST /riders/bank-details/verify."""

    bank_code: str = Field(..., min_length=2, max_length=10)
    bank_account_number: str = Field(..., min_length=10, max_length=10)

    @field_validator("bank_account_number")
    @classmethod
    def digits_only(cls, value: str) -> str:
        cleaned: str = value.strip()
        if not cleaned.isdigit():
            raise ValueError("Bank account number must be 10 digits.")
        return cleaned


class BankRead(BaseModel):
    """A supported bank."""

    name: str = Field(..., description="Bank display name.")
    code: str = Field(..., description="Bank code used by Monnify.")

class RiderRejectRequest(BaseModel):
    """Payload for POST /admin/riders/{id}/reject."""

    reason: str = Field(..., min_length=5, max_length=500)


# ---------- Responses ----------

class RiderProfileRead(BaseModel):
    """Full rider profile as returned to the rider themselves or to admin."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str

    id_type: IDType
    id_number: str
    id_photo_url: str
    selfie_url: str
    has_drivers_license: bool
    license_photo_url: str | None
    user_phone: str = ""

    bike_plate_number: str
    bike_photo_url: str
    bike_make_model: str | None

    bank_code: str | None
    bank_account_number: str | None
    bank_account_name: str | None
    bank_verified_at: datetime | None

    approval_status: ApprovalStatus
    rejection_reason: str | None
    approved_at: datetime | None
    rejected_at: datetime | None

    is_online: bool
    is_available: bool

    current_lat: Decimal | None
    current_lng: Decimal | None
    last_location_at: datetime | None
    
    rating_avg: Decimal
    total_trips: int

    created_at: datetime
    updated_at: datetime
    
    # ✅ ADD THIS VALIDATOR HERE
    @model_validator(mode="before")
    @classmethod
    def extract_user_phone(cls, data):
        # If data is a SQLAlchemy object (not a dict) and has a 'user' relationship
        if not isinstance(data, dict) and hasattr(data, "user") and data.user:
            # Convert the SQLAlchemy object columns into a dictionary
            data_dict = {c.name: getattr(data, c.name) for c in data.__table__.columns}
            # Add the nested phone number to the dictionary
            data_dict["user_phone"] = data.user.phone or ""
            return data_dict
        return data


class RiderPublicRead(BaseModel):
    """
    Public view of a rider — shown to buyers on an active order.

    Never exposes NIN, bank details, or exact location history.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    bike_plate_number: str
    bike_make_model: str | None
    rating_avg: Decimal
    total_trips: int
    has_drivers_license: bool