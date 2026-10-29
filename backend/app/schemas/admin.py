"""
Admin-only request and response schemas.

Used by /admin/orders and /admin/disputes routes. Distinct from the
buyer/rider order schemas because admin sees more fields and can
perform actions that regular users cannot.
"""

from datetime import datetime
from typing import Final

from pydantic import BaseModel, Field

from app.models.order import OrderStatus

# ---------- Constants ----------

_NOTES_MIN_LENGTH: Final[int] = 5
_NOTES_MAX_LENGTH: Final[int] = 1000


# ---------- Requests ----------

class ResolveDisputeRequest(BaseModel):
    """Payload for POST /admin/orders/{order_id}/resolve."""
    action: str = Field(
        ..., 
        description="Must be 'refund_buyer' or 'pay_rider'"),
    resolution_notes: str = Field(
        ...,
        min_length=5,
        max_length=2000,
    )


# ---------- Responses ----------

class AdminOrderListItem(BaseModel):
    """
    Compact order view for admin list endpoints.

    Only the fields needed to scan a queue at a glance.
    """

    id: str
    order_code: str
    status: OrderStatus
    buyer_id: str
    rider_id: str | None
    proposed_price: str
    agreed_price: str | None
    platform_fee: str | None
    rider_payout: str | None
    dispute_flagged: bool
    dispute_reason: str | None = None
    dispute_resolved_at: datetime | None = None   
    dispute_resolution_notes: str | None = None 
    created_at: datetime
    updated_at: datetime


class AdminOrderDetail(BaseModel):
    """
    Full order view for admin. Includes every field on the row plus
    a few convenience flags.
    """

    id: str
    order_code: str
    status: OrderStatus
    buyer_id: str
    rider_id: str | None

    pickup_address: str
    pickup_lat: str | None
    pickup_lng: str | None
    pickup_contact_name: str | None
    pickup_contact_phone: str | None

    dropoff_address: str
    dropoff_lat: str | None
    dropoff_lng: str | None
    recipient_name: str
    recipient_phone: str

    item_description: str
    item_size: str
    item_photo_url: str | None
    special_notes: str | None

    proposed_price: str
    agreed_price: str | None
    platform_fee: str | None
    rider_payout: str | None

    cancellation_reason: str | None
    cancelled_by: str | None

    confirmation_method: str
    auto_confirmed: bool

    dispute_flagged: bool
    dispute_reason: str | None = None
    dispute_raised_at: datetime | None
    dispute_resolved_at: datetime | None
    dispute_resolution_notes: str | None

    created_at: datetime
    updated_at: datetime
    accepted_at: datetime | None
    paid_at: datetime | None
    picked_up_at: datetime | None
    in_transit_at: datetime | None
    delivered_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None


class AdminOrderListResponse(BaseModel):
    """Paginated admin order list."""

    items: list[AdminOrderListItem]
    total: int
    limit: int
    offset: int