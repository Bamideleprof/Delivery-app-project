"""
Pydantic schemas for order creation, negotiation, and lifecycle.
"""

from datetime import datetime
from decimal import Decimal
from typing import Final

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.order import ConfirmationMethod, ItemSize, OrderStatus

# ---------- Constants ----------

_MIN_PRICE: Final[Decimal] = Decimal("100")
_MAX_PRICE: Final[Decimal] = Decimal("100000")
_MAX_ADDRESS_LENGTH: Final[int] = 500
_MAX_DESCRIPTION_LENGTH: Final[int] = 1000
_MAX_URL_LENGTH: Final[int] = 500


# ---------- Requests ----------

class OrderCreateRequest(BaseModel):
    """Payload for POST /orders (buyer creates a delivery request)."""

    pickup_address: str = Field(..., min_length=5, max_length=_MAX_ADDRESS_LENGTH)
    pickup_lat: Decimal | None = Field(default=None, ge=Decimal("-90"), le=Decimal("90"))
    pickup_lng: Decimal | None = Field(default=None, ge=Decimal("-180"), le=Decimal("180"))
    pickup_contact_name: str | None = Field(default=None, max_length=150)
    pickup_contact_phone: str | None = Field(default=None, max_length=15)

    dropoff_address: str = Field(..., min_length=5, max_length=_MAX_ADDRESS_LENGTH)
    dropoff_lat: Decimal | None = Field(default=None, ge=Decimal("-90"), le=Decimal("90"))
    dropoff_lng: Decimal | None = Field(default=None, ge=Decimal("-180"), le=Decimal("180"))
    recipient_name: str = Field(..., min_length=2, max_length=150)
    recipient_phone: str = Field(..., min_length=10, max_length=15)

    item_description: str = Field(..., min_length=3, max_length=_MAX_DESCRIPTION_LENGTH)
    item_size: ItemSize
    item_photo_url: str | None = Field(default=None, max_length=_MAX_URL_LENGTH)
    special_notes: str | None = Field(default=None, max_length=_MAX_DESCRIPTION_LENGTH)

    proposed_price: Decimal = Field(..., ge=_MIN_PRICE, le=_MAX_PRICE)
    
    scheduled_for: datetime | None = None

    @field_validator("recipient_phone", "pickup_contact_phone")
    @classmethod
    def normalize_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned: str = value.strip().replace(" ", "").replace("-", "")
        if cleaned.startswith("+"):
            cleaned = cleaned[1:]
        if cleaned.startswith("0"):
            cleaned = "234" + cleaned[1:]
        return cleaned


class PriceProposeRequest(BaseModel):
    """Payload for POST /orders/{id}/propose-price."""
    amount: Decimal = Field(..., ge=_MIN_PRICE, le=_MAX_PRICE)


class MarkArrivedRequest(BaseModel):
    """Payload for POST /orders/{id}/rider-arrived."""
    photo_url: str | None = Field(default=None)


class QRConfirmRequest(BaseModel):
    """Payload for POST /orders/{id}/confirm-delivery."""
    # ✅ Updated to match the 6-digit PIN from the frontend
    token: str = Field(..., min_length=6, max_length=6)


class OrderCancelRequest(BaseModel):
    """Payload for POST /orders/{id}/cancel."""
    reason: str = Field(..., min_length=5, max_length=500)


class OrderDisputeRequest(BaseModel):
    """Payload for POST /orders/{id}/dispute."""
    reason: str = Field(..., min_length=5, max_length=_MAX_DESCRIPTION_LENGTH)


class RateOrderRequest(BaseModel):
    """Payload for POST /orders/{id}/rate."""
    score: int = Field(..., ge=1, le=5, description="Rating from 1 to 5 stars")
    comment: str | None = Field(default=None, max_length=500)


# ---------- Responses ----------

class OrderRead(BaseModel):
    """Full order view."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    order_code: str
    buyer_id: str
    rider_id: str | None

    pickup_address: str
    pickup_lat: Decimal | None
    pickup_lng: Decimal | None
    pickup_contact_name: str | None
    pickup_contact_phone: str | None

    dropoff_address: str
    dropoff_lat: Decimal | None
    dropoff_lng: Decimal | None
    recipient_name: str
    recipient_phone: str

    item_description: str
    item_size: ItemSize
    item_photo_url: str | None
    special_notes: str | None

    proposed_price: Decimal
    agreed_price: Decimal | None
    platform_fee: Decimal | None
    rider_payout: Decimal | None

    status: OrderStatus
    cancellation_reason: str | None
    cancelled_by: str | None

    confirmation_method: ConfirmationMethod
    qr_verified_at: datetime | None
    buyer_confirmed_at: datetime | None
    auto_confirmed: bool
    is_rated: bool
    delivery_photo_url: str | None
    rider_marked_arrived_at: datetime | None

    dispute_flagged: bool
    dispute_reason: str | None
    dispute_raised_at: datetime | None
    dispute_resolved_at: datetime | None
    dispute_resolution_notes: str | None

    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None
    accepted_at: datetime | None
    paid_at: datetime | None
    picked_up_at: datetime | None
    in_transit_at: datetime | None
    delivered_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    
    scheduled_for: datetime | None = None


class OrderReadWithQR(OrderRead):
    """
    OrderRead plus any extra fields required by the UI.
    The QR token is no longer included here for security; it is 
    generated separately via the /delivery-qr endpoint.
    """
    pass # ✅ Fixed: Removed the missing delivery_qr_token field


class OrderAvailableRead(BaseModel):
    """Masked order view for riders browsing available orders."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    order_code: str
    pickup_address: str
    pickup_lat: Decimal | None
    pickup_lng: Decimal | None
    dropoff_address: str
    dropoff_lat: Decimal | None
    dropoff_lng: Decimal | None
    item_description: str
    item_size: ItemSize
    proposed_price: Decimal
    status: OrderStatus
    created_at: datetime