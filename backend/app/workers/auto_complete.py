"""
Auto-complete worker.

Runs every 5 minutes. Finds orders in IN_TRANSIT status where the rider
marked arrival more than `AUTO_CONFIRM_HOURS` hours ago and the buyer
has not confirmed or disputed. These are auto-completed, and the rider's
pending balance is released to available.

This protects riders from a buyer who goes silent after delivery.
"""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.config import get_settings
from app.database import AsyncSessionLocal
from app.models.order import Order, OrderStatus
from app.models.wallet_transaction import WalletTransactionType
from app.services import wallet_service, chat_service
from app.websockets.manager import manager

logger = logging.getLogger(__name__)
settings = get_settings()


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def run_auto_complete() -> int:
    """
    One pass of the auto-complete worker.

    Returns the number of orders auto-completed.
    """
    cutoff: datetime = _now() - timedelta(hours=settings.AUTO_CONFIRM_HOURS)

    async with AsyncSessionLocal() as db:
        stmt = (
            select(Order)
            .where(Order.status == OrderStatus.IN_TRANSIT)
            .where(Order.rider_marked_arrived_at.is_not(None))
            .where(Order.rider_marked_arrived_at < cutoff)
            .where(Order.dispute_flagged.is_(False))
        )
        result = await db.execute(stmt)
        orders: list[Order] = list(result.scalars().all())

        if not orders:
            return 0

        for order in orders:
            if order.rider_id is None or order.rider_payout is None:
                logger.warning(
                    "Order %s missing rider/payout; skipping auto-complete.",
                    order.id,
                )
                continue

            try:
                await wallet_service.release_pending(
                    db,
                    user_id=order.rider_id,
                    amount=order.rider_payout,
                    order_id=order.id,
                )
                now: datetime = _now()
                order.status = OrderStatus.DELIVERED
                await _announce_auto_complete(
                    db,
                    order,
                    actor_id=order.rider_id,
                    content=(
                        "Order auto-completed after the confirmation window. "
                        "Rider has been paid."
                    ),
                )
                order.auto_confirmed = True
                order.delivered_at = now
                await db.flush()
                logger.info(
                    "Order %s (%s) auto-completed after %sh.",
                    order.id,
                    order.order_code,
                    settings.AUTO_CONFIRM_HOURS,
                )
            except Exception:
                await db.rollback()
                logger.exception(
                    "Auto-complete failed for order %s.", order.id
                )

        await db.commit()

    return len(orders)


async def _announce_auto_complete(db, order, *, actor_id: str, content: str) -> None:
    """Post a system message for a worker-driven state change."""
    from app.schemas.message import MessageRead

    try:
        message = await chat_service.post_system_message(
            db,
            order=order,
            actor_id=actor_id,
            content=content,
        )
        payload = MessageRead.model_validate(message).model_dump(mode="json")
        await manager.broadcast(
            order.id,
            {"event": "system", "data": payload},
        )
    except Exception:
        logger.exception(
            "Auto-complete announcement failed for order %s", order.id
        )