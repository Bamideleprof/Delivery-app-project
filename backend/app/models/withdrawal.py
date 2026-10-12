"""
Withdrawal model — one row per rider payout attempt.

Records the exact bank details at the moment of request (a snapshot),
so later changes to the rider's saved bank account cannot rewrite
history. Every withdrawal is tied to a Monnify transfer attempt via
`provider_reference`.

Status lifecycle:
    PENDING     → just created, not yet sent to provider
    PROCESSING  → sent to Monnify, awaiting webhook
    SUCCESS     → funds delivered to rider's bank
    FAILED      → provider rejected or transfer reversed
"""

import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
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

class WithdrawalStatus(str, Enum):
    """Lifecycle of a single payout attempt."""

    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"


# ---------- Model ----------

class Withdrawal(Base):
    """
    A rider's request to move funds from their wallet to their bank.

    The `amount` is what the rider asked for. `fee` is the transfer cost
    (deducted from the rider). `net_amount` is what lands in their bank:
        net_amount = amount - fee

    Bank fields are snapshotted from the rider's profile at creation
    time, so changing bank details later does not rewrite past rows.
    """

    __tablename__ = "withdrawals"

    __table_args__ = (
        Index("ix_withdrawals_rider_created", "rider_id", "created_at"),
        Index("ix_withdrawals_status_created", "status", "created_at"),
        Index("ix_withdrawals_provider_ref", "provider_reference"),
    )

    # ---- Identity ----
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    rider_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # ---- Amounts ----
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    fee: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    net_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    # ---- Bank details (snapshot) ----
    bank_code: Mapped[str] = mapped_column(String(10), nullable=False)
    bank_account_number: Mapped[str] = mapped_column(String(20), nullable=False)
    bank_account_name: Mapped[str] = mapped_column(String(150), nullable=False)

    # ---- Provider ----
    provider: Mapped[str] = mapped_column(
        String(20), nullable=False, default="monnify"
    )
    provider_reference: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    # ---- Status ----
    status: Mapped[WithdrawalStatus] = mapped_column(
        SQLEnum(
            WithdrawalStatus,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
        default=WithdrawalStatus.PENDING,
        index=True,
    )
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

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
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    # ---- Relationship ----
    rider: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return (
            f"<Withdrawal rider={self.rider_id} amount={self.amount} "
            f"status={self.status.value}>"
        )