"""
Order model — the core entity of the platform.

Represents one delivery request from a buyer. Tracks the full lifecycle:
creation, negotiation with a rider, payment, pickup, transit, delivery
confirmation, and completion (or cancellation/failure/refund).

Two foreign keys point at `users`:
    - buyer_id   → the buyer who created the order
    - rider_id   → the rider who accepted it (nullable until acceptance)

A third nullable FK (`cancelled_by`) records who cancelled, if applicable.
"""

import secrets
import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User


# ---------- Enums ----------

class OrderStatus(str, Enum):
    """
    Full lifecycle states for an order.

    Happy path:
        REQUESTED → NEGOTIATING → AGREED → PAID → PICKED_UP → IN_TRANSIT
        → DELIVERED → COMPLETED

    Terminal / off-path:
        CANCELLED, FAILED, EXPIRED, REFUNDED
    """

    REQUESTED = "requested"
    NEGOTIATING = "negotiating"
    AGREED = "agreed"
    PAID = "paid"
    PICKED_UP = "picked_up"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    COMPLETED = "completed"
    DISPUTED = "disputed"
    CANCELLED = "cancelled"
    FAILED = "failed"
    EXPIRED = "expired"
    REFUNDED = "refunded"


class ItemSize(str, Enum):
    """Coarse size classification for pricing/vehicle fit."""

    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"


class ConfirmationMethod(str, Enum):
    """How delivery is confirmed at dropoff."""

    MANUAL = "manual"
    QR = "qr"


# ---------- Helpers ----------

_ORDER_CODE_ALPHABET: str = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_ORDER_CODE_SUFFIX_LENGTH: int = 6
_ORDER_CODE_PREFIX: str = "EK"


def generate_order_code() -> str:
    """
    Generate a human-readable order code, e.g. "EK-8F3K2A".

    Uses an alphabet that excludes visually ambiguous characters
    (0/O, 1/I/L) so codes can be read aloud or typed without confusion.

    Returns:
        A short, uppercase code with a fixed prefix.
    """
    suffix: str = "".join(
        secrets.choice(_ORDER_CODE_ALPHABET)
        for _ in range(_ORDER_CODE_SUFFIX_LENGTH)
    )
    return f"{_ORDER_CODE_PREFIX}-{suffix}"


def generate_qr_token() -> str:
    """
    Generate a URL-safe random token used as the QR payload for delivery.

    Long enough to be practically unguessable (32 bytes ≈ 256 bits).
    """
    return secrets.token_urlsafe(32)


# ---------- Model ----------

class Order(Base):
    """
    A single delivery request.

    Lifecycle is driven by `status`. Every state transition should update
    the corresponding `*_at` timestamp so the full history is auditable.
    """

    __tablename__ = "orders"

    __table_args__ = (
        UniqueConstraint("order_code", name="uq_orders_order_code"),
        UniqueConstraint("delivery_qr_token", name="uq_orders_delivery_qr_token"),
        Index("ix_orders_buyer_status", "buyer_id", "status"),
        Index("ix_orders_rider_status", "rider_id", "status"),
        Index("ix_orders_status_created", "status", "created_at"),
        Index("ix_orders_expires_at", "expires_at"),
    )

    # ---- Identity ----
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    order_code: Mapped[str] = mapped_column(
        String(12),
        nullable=False,
        default=generate_order_code,
        index=True,
    )

    # ---- Parties ----
    buyer_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    rider_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # ---- Pickup ----
    pickup_address: Mapped[str] = mapped_column(Text, nullable=False)
    pickup_lat: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 7), nullable=True
    )
    pickup_lng: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 7), nullable=True
    )
    pickup_contact_name: Mapped[str | None] = mapped_column(
        String(150), nullable=True
    )
    pickup_contact_phone: Mapped[str | None] = mapped_column(
        String(15), nullable=True
    )

    # ---- Dropoff ----
    dropoff_address: Mapped[str] = mapped_column(Text, nullable=False)
    dropoff_lat: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 8), nullable=True
    )
    dropoff_lng: Mapped[Decimal | None] = mapped_column(
        Numeric(11, 8), nullable=True
    )
    recipient_name: Mapped[str] = mapped_column(String(150), nullable=False)
    recipient_phone: Mapped[str] = mapped_column(String(15), nullable=False)

    # ---- Item ----
    item_description: Mapped[str] = mapped_column(Text, nullable=False)
    item_size: Mapped[ItemSize] = mapped_column(
        SQLEnum(ItemSize, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
    )
    item_photo_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )
    special_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ---- Pricing ----
    proposed_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    agreed_price: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    platform_fee: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    rider_payout: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )

    # ---- Status ----
    status: Mapped[OrderStatus] = mapped_column(
        SQLEnum(OrderStatus, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
        default=OrderStatus.REQUESTED,
        index=True,
    )
    
        # Customers can schedule deliveries for later instead of just "now"
    scheduled_for: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
        )
    
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancelled_by: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # ---- Delivery confirmation ----
    confirmation_method: Mapped[ConfirmationMethod] = mapped_column(
        SQLEnum(
            ConfirmationMethod,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
        default=ConfirmationMethod.MANUAL,
    )
    delivery_qr_token: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        default=generate_qr_token,
    )
    qr_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    buyer_confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    auto_confirmed: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    is_rated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False) 
    delivery_photo_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )
    rider_marked_arrived_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    # ---- Dispute ----
    dispute_flagged: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    dispute_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    dispute_raised_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    dispute_resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    dispute_resolution_notes: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    # ---- Lifecycle timestamps ----
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP"),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"),
        nullable=False,
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    paid_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    picked_up_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    in_transit_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    # ---- Relationships ----
    buyer: Mapped["User"] = relationship(
        "User",
        foreign_keys=[buyer_id],
        back_populates="orders_as_buyer",
    )
    rider: Mapped["User | None"] = relationship(
        "User",
        foreign_keys=[rider_id],
        back_populates="orders_as_rider",
    )

    def __repr__(self) -> str:
        return (
            f"<Order code={self.order_code} status={self.status.value} "
            f"buyer={self.buyer_id} rider={self.rider_id}>"
        )