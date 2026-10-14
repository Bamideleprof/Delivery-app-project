"""
Message model — per-order chat between buyer and rider.

Each message belongs to exactly one order. Visibility is limited to
the buyer and rider of that order (plus admin). System messages are
inserted by the platform to narrate state changes.
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.mysql import DATETIME
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.order import Order
    from app.models.user import User


# ---------- Enums ----------

class MessageType(str, Enum):
    """Classification of a message."""

    TEXT = "text"
    IMAGE = "image"
    SYSTEM = "system"


# ---------- Model ----------

class Message(Base):
    """
    A single chat message within an order thread.

    `sender_id` is always a real user id (buyer or rider) — even for
    system messages, we attribute them to the actor that triggered the
    event so the UI can color them differently without needing a fake
    admin user.
    """

    __tablename__ = "messages"

    __table_args__ = (
        Index("ix_messages_order_created", "order_id", "created_at"),
        Index("ix_messages_sender_created", "sender_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    order_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    sender_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    message_type: Mapped[MessageType] = mapped_column(
        SQLEnum(MessageType, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
        default=MessageType.TEXT,
    )

    content: Mapped[str] = mapped_column(Text, nullable=False)
    attachment_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    read_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DATETIME(fsp=6),
        server_default=text("CURRENT_TIMESTAMP(6)"),
        nullable=False,
    )

    # ---- Relationships ----
    order: Mapped["Order"] = relationship("Order")
    sender: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return (
            f"<Message order={self.order_id} sender={self.sender_id} "
            f"type={self.message_type.value}>"
        )