"""
Chat business logic — per-order message threads.

Handles message creation, listing, read tracking, and system messages.
Authorization is enforced upstream (the sender must be a party to the
order), but we re-verify here as a safety net.
"""

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, ValidationError
from app.models.message import Message, MessageType
from app.models.order import Order
from app.models.user import User, UserRole


# ---------- Domain errors ----------

class NotAnOrderPartyError(AuthorizationError):
    """Raised when a user tries to read/write a thread they don't belong to."""

    code: str = "not_an_order_party"

    def __init__(self, user_id: str, order_id: str) -> None:
        super().__init__(
            message="You are not a participant in this order's chat.",
            context={"user_id": user_id, "order_id": order_id},
        )


# ---------- Helpers ----------

def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _assert_party(order: Order, user: User) -> None:
    """Raise unless the user is the buyer, the rider, or an admin."""
    if user.role == UserRole.ADMIN:
        return
    if user.id not in (order.buyer_id, order.rider_id):
        raise NotAnOrderPartyError(user_id=user.id, order_id=order.id)


# ---------- Reads ----------

async def list_messages(
    db: AsyncSession,
    *,
    order: Order,
    user: User,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Message], int]:
    """
    Return (messages, total_count) for an order, oldest-first within the
    page. The client can reverse for display.
    """
    _assert_party(order, user)

    count_stmt = (
        select(func.count())
        .select_from(Message)
        .where(Message.order_id == order.id)
    )
    count_result = await db.execute(count_stmt)
    total: int = count_result.scalar_one()

    # Newest-first for pagination, then reverse for display.
    stmt = (
        select(Message)
        .where(Message.order_id == order.id)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(stmt)
    rows = list(result.scalars().all())
    rows.reverse()
    return rows, total


async def unread_count(
    db: AsyncSession,
    *,
    order: Order,
    user: User,
) -> int:
    """Number of messages in this thread the user has not read."""
    _assert_party(order, user)
    stmt = (
        select(func.count())
        .select_from(Message)
        .where(Message.order_id == order.id)
        .where(Message.sender_id != user.id)
        .where(Message.read_at.is_(None))
    )
    result = await db.execute(stmt)
    return result.scalar_one()


# ---------- Writes ----------

async def create_message(
    db: AsyncSession,
    *,
    order: Order,
    sender: User,
    content: str,
    message_type: MessageType = MessageType.TEXT,
    attachment_url: str | None = None,
) -> Message:
    """
    Create a user-authored message.

    Caller must pass message_type != SYSTEM; use post_system_message
    for platform messages.
    """
    _assert_party(order, sender)

    if message_type == MessageType.SYSTEM:
        raise ValidationError(
            "Use post_system_message for system messages."
        )
    if message_type == MessageType.IMAGE and not attachment_url:
        raise ValidationError(
            "Image messages require an attachment_url."
        )

    message: Message = Message(
        order_id=order.id,
        sender_id=sender.id,
        message_type=message_type,
        content=content,
        attachment_url=attachment_url,
    )
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message


async def post_system_message(
    db: AsyncSession,
    *,
    order: Order,
    actor_id: str,
    content: str,
) -> Message:
    """
    Insert a system message attributed to the actor who triggered it.

    Commits internally — call sites typically invoke this right after
    changing order state so the message lands in the same breath.
    """
    message: Message = Message(
        order_id=order.id,
        sender_id=actor_id,
        message_type=MessageType.SYSTEM,
        content=content,
    )
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message


async def mark_messages_read(
    db: AsyncSession,
    *,
    order: Order,
    user: User,
) -> int:
    """
    Mark all unread messages from the OTHER party as read.

    Returns the number of rows updated.
    """
    _assert_party(order, user)
    stmt = (
        select(Message)
        .where(Message.order_id == order.id)
        .where(Message.sender_id != user.id)
        .where(Message.read_at.is_(None))
    )
    result = await db.execute(stmt)
    unread: list[Message] = list(result.scalars().all())
    now: datetime = _now()
    for m in unread:
        m.read_at = now
    await db.commit()
    return len(unread)