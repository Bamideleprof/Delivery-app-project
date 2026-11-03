"""
RiderProfile model — verification, vehicle, bank, and status for riders.

One row per user with role=rider. Created when a rider submits an
application via POST /riders/apply. Updated as they go online/offline,
change location, or when an admin approves/rejects them.
"""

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
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User


# ---------- Enums ----------

class IDType(str, Enum):
    """Accepted identity document types."""

    NIN = "nin"
    VOTERS_CARD = "voters_card"
    DRIVERS_LICENSE = "drivers_license"
    PASSPORT = "passport"


class ApprovalStatus(str, Enum):
    """Rider application lifecycle states."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


# ---------- Model ----------

class RiderProfile(Base):
    """
    Extended profile for users with role=rider.

    Holds identity documents, vehicle details, bank details for payouts,
    approval state, current online/availability flags, live location,
    and performance metrics.

    Relationship:
        user (one-to-one via user_id, unique constraint).
    """

    __tablename__ = "rider_profiles"

    __table_args__ = (
        # Fast lookups for order matching: "find approved, online,
        # available riders near pickup."
        Index(
            "ix_rider_profiles_dispatch",
            "approval_status",
            "is_online",
            "is_available",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )

    # ---- Identity documents ----
    id_type: Mapped[IDType] = mapped_column(
        SQLEnum(IDType, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
    )
    id_number: Mapped[str] = mapped_column(String(50), nullable=False)
    id_photo_url: Mapped[str] = mapped_column(String(500), nullable=False)
    selfie_url: Mapped[str] = mapped_column(String(500), nullable=False)

    # Driver's license is optional — riders without one can still be approved.
    has_drivers_license: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    license_photo_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    # ---- Vehicle ----
    bike_plate_number: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
    )
    bike_photo_url: Mapped[str] = mapped_column(String(500), nullable=False)
    bike_make_model: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    # ---- Bank details (verified via Monnify before first withdrawal) ----
    bank_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    bank_account_number: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )
    bank_account_name: Mapped[str | None] = mapped_column(
        String(150), nullable=True
    )
    bank_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    # ---- Approval / lifecycle ----
    approval_status: Mapped[ApprovalStatus] = mapped_column(
        SQLEnum(ApprovalStatus, values_callable=lambda e: [m.value for m in e]),
        default=ApprovalStatus.PENDING,
        nullable=False,
        index=True,
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # ---- Availability ----
    is_online: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    is_available: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    # ---- Live location (updated while online) ----
    current_lat: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 8), nullable=True
    )
    current_lng: Mapped[Decimal | None] = mapped_column(
        Numeric(11, 8), nullable=True
    )
    last_location_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    # ---- Performance (lifetime earnings live in Wallet.total_earned) ----
    rating_avg: Mapped[Decimal] = mapped_column(
        Numeric(3, 2), default=Decimal("0.00"), nullable=False
    )
    total_trips: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    # ---- Timestamps ----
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

    # ---- Relationship ----
    user: Mapped["User"] = relationship("User", back_populates="rider_profile")

    def __repr__(self) -> str:
        return (
            f"<RiderProfile user_id={self.user_id} "
            f"status={self.approval_status} "
            f"online={self.is_online} available={self.is_available}>"
        )