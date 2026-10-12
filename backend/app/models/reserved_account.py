"""
ReservedAccount model — one permanent virtual bank account per user.

Buyers fund their wallet by transferring to this account. The account
is created once via Monnify and reused for every top-up.

The pair (bank_code, account_number) is unique and is the identifier
Monnify echoes back in SUCCESSFUL_TRANSACTION webhooks.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class ReservedAccount(Base):
    """
    A user's permanent virtual account for wallet funding.

    One per user. Account details never change after creation — the user
    can share the account number the same way they'd share their own
    bank account.
    """

    __tablename__ = "reserved_accounts"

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

    # Monnify's own reference for this account. Persisted so we can
    # reconcile if the account ever needs to be re-queried.
    account_reference: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )

    bank_code: Mapped[str] = mapped_column(String(10), nullable=False)
    bank_name: Mapped[str] = mapped_column(String(100), nullable=False)
    account_number: Mapped[str] = mapped_column(
        String(20), nullable=False, unique=True, index=True
    )
    account_name: Mapped[str] = mapped_column(String(150), nullable=False)

    # Snapshot of the customer info shared with Monnify at creation.
    customer_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    customer_name: Mapped[str] = mapped_column(String(150), nullable=False)

    # Reserved accounts are permanent. Track when it was provisioned.
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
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

    user: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return (
            f"<ReservedAccount user={self.user_id} "
            f"{self.bank_name} {self.account_number}>"
        )