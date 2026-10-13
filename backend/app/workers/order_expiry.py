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

logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def run_order_expiry() -> int:
    """
    One pass of the expiry worker.

    Returns the number of orders expired.
    """
    now: datetime = _now()

    async with AsyncSessionLocal() as db:
        # Find candidates first for logging.
        candidates_stmt = (
            select(Order.id, Order.order_code)
            .where(Order.status == OrderStatus.REQUESTED)
            .where(Order.expires_at.is_not(None))
            .where(Order.expires_at < now)
        )
        result = await db.execute(candidates_stmt)
        candidates: list[tuple[str, str]] = list(result.all())

        if not candidates:
            return 0

        order_ids: list[str] = [c[0] for c in candidates]
        update_stmt = (
            update(Order)
            .where(Order.id.in_(order_ids))
            .values(status=OrderStatus.EXPIRED)
        )
        await db.execute(update_stmt)
        await db.commit()

        for order_id, code in candidates:
            logger.info("Order %s (%s) expired.", order_id, code)

    return len(candidates)