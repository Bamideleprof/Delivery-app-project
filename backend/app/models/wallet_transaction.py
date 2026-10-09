"""
WalletTransaction model — append-only ledger of all balance changes.

Every credit or debit to any wallet gets a row here. Rows are never
updated or deleted. This is the source of truth for dispute resolution
and financial reporting.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    JSON,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.order import Order
    from app.models.user import User
    from app.models.wallet import Wallet


# ---------- Enums ----------

class WalletTransactionType(str, Enum):
    """Classification of every wallet movement."""

    TOPUP = "topup"                        # bank → wallet (buyer fund)
    ORDER_PAYMENT = "order_payment"        # buyer pays for a delivery
    TRIP_PENDING = "trip_pending"          # rider's pending credit on payment
    TRIP_COMPLETED = "trip_completed"      # pending → available after delivery
    TRIP_REVERSED = "trip_reversed"        # pending credit removed on failure
    REFUND_TO_WALLET = "refund_to_wallet"  # buyer refunded
    REFUND_FROM_RIDER = "refund_from_rider"# rider's payout clawed back
    WITHDRAWAL = "withdrawal"              # wallet → bank (rider payout)
    WITHDRAWAL_FEE = "withdrawal_fee"      # transfer fee
    ADJUSTMENT = "adjustment"              # manual admin correction


class BalanceType(str, Enum):
    """Which sub-balance of the wallet the transaction affects."""

    AVAILABLE = "available"
    PENDING = "pending"


# ---------- Model ----------

class WalletTransaction(Base):
    """
    One row per wallet balance change.

    Invariants:
        - Never UPDATE or DELETE rows.
        - `amount` is signed: positive = credit, negative = debit.
        - `balance_after` is the wallet's balance *of that type* immediately
          after this transaction, captured inside the same DB transaction.
    """

    __tablename__ = "wallet_transactions"

    __table_args__ = (
        Index("ix_wallet_tx_wallet_created", "wallet_id", "created_at"),
        Index("ix_wallet_tx_user_created", "user_id", "created_at"),
        Index("ix_wallet_tx_order", "order_id"),
        Index("ix_wallet_tx_type", "type"),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    wallet_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("wallets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    order_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("orders.id", ondelete="SET NULL"),
        nullable=True,
    )

    type: Mapped[WalletTransactionType] = mapped_column(
        SQLEnum(
            WalletTransactionType,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )

    balance_type: Mapped[BalanceType] = mapped_column(
        SQLEnum(BalanceType, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
    )

    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    balance_after: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    reference: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP"),
        nullable=False,
    )

    # ---- Relationships ----
    wallet: Mapped["Wallet"] = relationship("Wallet")
    user: Mapped["User"] = relationship("User")
    order: Mapped["Order | None"] = relationship("Order")

    def __repr__(self) -> str:
        return (
            f"<WalletTransaction type={self.type.value} "
            f"balance_type={self.balance_type.value} amount={self.amount} "
            f"balance_after={self.balance_after}>"
        )