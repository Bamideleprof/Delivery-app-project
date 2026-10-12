"""
WalletTopup model — one row per incoming funding event.

Created when a Monnify SUCCESSFUL_TRANSACTION webhook lands for a
reserved account. Every topup is idempotent on `provider_reference`,
so duplicate webhooks are ignored.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Numeric,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class WalletTopup(Base):
    """
    A single wallet funding event.

    The `provider_reference` (Monnify's transaction reference) is
    unique, which guarantees that a repeated webhook cannot credit the
    user twice.
    """

    __tablename__ = "wallet_topups"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    provider: Mapped[str] = mapped_column(
        String(20), nullable=False, default="monnify"
    )
    provider_reference: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True, index=True
    )

    # Snapshot of the payer's details as reported by the provider.
    sender_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    sender_bank: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sender_account_number: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )

    # The virtual account that received the funds.
    virtual_account_number: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP"),
        nullable=False,
    )

    user: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return (
            f"<WalletTopup user={self.user_id} amount={self.amount} "
            f"ref={self.provider_reference}>"
        )