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

    phone: Mapped[str] = mapped_column(String(15), unique=True, nullable=False, index=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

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