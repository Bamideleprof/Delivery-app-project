"""
Order expiry worker.

Marks any order still in REQUESTED status whose `expires_at` has passed
as EXPIRED. Runs frequently (every minute) so riders never see stale
requests in their queue.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy import select, update

from app.database import AsyncSessionLocal
from app.models.order import Order, OrderStatus

from app.services import chat_service
from app.websockets.manager import manager

logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def run_order_expiry() -> int:
    """
    One pass of the expiry worker.

    Returns the number of orders expired.
    """
    from app.models.order import Order  # local import to avoid cycles at module load
    from app.schemas.message import MessageRead

    now: datetime = _now()
    expired_count = 0

    async with AsyncSessionLocal() as db:
        stmt = (
            select(Order)
            .where(Order.status == OrderStatus.REQUESTED)
            .where(Order.expires_at.is_not(None))
            .where(Order.expires_at < now)
        )
        result = await db.execute(stmt)
        orders: list[Order] = list(result.scalars().all())

        for order in orders:
            order.status = OrderStatus.EXPIRED
            await db.flush()
            expired_count += 1
            logger.info("Order %s (%s) expired.", order.id, order.order_code)

            try:
                message = await chat_service.post_system_message(
                    db,
                    order=order,
                    actor_id=order.buyer_id,
                    content="Order expired — no rider accepted in time.",
                )
                payload = MessageRead.model_validate(message).model_dump(
                    mode="json"
                )
                await manager.broadcast(
                    order.id,
                    {"event": "system", "data": payload},
                )
            except Exception:
                logger.exception(
                    "Expiry announcement failed for order %s", order.id
                )

        await db.commit()

    return expired_count