"""
User model — buyers, riders, and admins.
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum as SQLEnum, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.order import Order
    from app.models.rider_profile import RiderProfile
    from app.models.wallet import Wallet


class UserRole(str, Enum):
    """User roles. Stored as strings in the DB for readability."""

    BUYER = "buyer"
    RIDER = "rider"
    ADMIN = "admin"


class User(Base):
    """
    A platform user.

    Both buyers and riders live in this table — differentiated by `role`.
    Riders have an additional `RiderProfile` row with vehicle and verification data.
    """

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    phone: Mapped[str] = mapped_column(String(20), unique=True, nullable=True, index=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True, index=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # ✅ ADD THESE TWO LINES:for BVN and NIN for monnify API
    bvn: Mapped[str | None] = mapped_column(String(11), nullable=True)
    nin: Mapped[str | None] = mapped_column(String(11), nullable=True)
    # ✅ Add these new fields
    bank_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    account_number: Mapped[str | None] = mapped_column(String(10), nullable=True)
    account_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # OTP for email using resend.com for email and arkesel for SMS all free tiers.
    reset_otp: Mapped[str | None] = mapped_column(String(6), nullable=True)
    reset_otp_expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    role: Mapped[UserRole] = mapped_column(
        SQLEnum(UserRole, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
        index=True,
    )

    profile_photo: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=text("CURRENT_TIMESTAMP"), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"),
        nullable=False,
    )

    wallet: Mapped["Wallet"] = relationship(
        "Wallet",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    
    rider_profile: Mapped["RiderProfile | None"] = relationship(
        "RiderProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    
    orders_as_buyer: Mapped[list["Order"]] = relationship(
        "Order",
        foreign_keys="Order.buyer_id",
        back_populates="buyer",
    )

    orders_as_rider: Mapped[list["Order"]] = relationship(
        "Order",
        foreign_keys="Order.rider_id",
        back_populates="rider",
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} role={self.role} phone={self.phone}>"