"""
Admin business logic — order listing, dispute review, and resolution.
"""

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models.order import Order, OrderStatus
from app.services import wallet_service

# ---------- Domain errors ----------

class OrderNotFoundError(NotFoundError):
    code: str = "order_not_found"
    def __init__(self, order_id: str) -> None:
        super().__init__(message="Order not found.", context={"order_id": order_id})

class NotADisputedOrderError(BusinessRuleError):
    code: str = "not_a_disputed_order"
    def __init__(self, order_id: str) -> None:
        super().__init__(message="This order has no open dispute.", context={"order_id": order_id})

class DisputeAlreadyResolvedError(BusinessRuleError):
    code: str = "dispute_already_resolved"
    def __init__(self, order_id: str) -> None:
        super().__init__(message="This dispute has already been resolved.", context={"order_id": order_id})

# ---------- Helpers ----------

def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

# ---------- Queries ----------

async def list_orders(
    db: AsyncSession,
    *,
    status: OrderStatus | None = None,
    buyer_id: str | None = None,
    rider_id: str | None = None,
    dispute_flagged: bool | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Order], int]:
    filters = []
    if status is not None: filters.append(Order.status == status)
    if buyer_id is not None: filters.append(Order.buyer_id == buyer_id)
    if rider_id is not None: filters.append(Order.rider_id == rider_id)
    if dispute_flagged is not None: filters.append(Order.dispute_flagged.is_(dispute_flagged))
    if created_from is not None: filters.append(Order.created_at >= created_from)
    if created_to is not None: filters.append(Order.created_at <= created_to)

    count_stmt = select(func.count()).select_from(Order)
    if filters: count_stmt = count_stmt.where(*filters)
    count_result = await db.execute(count_stmt)
    total: int = count_result.scalar_one()

    stmt = select(Order).order_by(Order.created_at.desc())
    if filters: stmt = stmt.where(*filters)
    stmt = stmt.limit(limit).offset(offset)
    result = await db.execute(stmt)
    return list(result.scalars().all()), total

async def get_order(db: AsyncSession, order_id: str) -> Order:
    stmt = select(Order).where(Order.id == order_id)
    result = await db.execute(stmt)
    order: Order | None = result.scalar_one_or_none()
    if order is None: raise OrderNotFoundError(order_id=order_id)
    return order

async def list_disputes(
    db: AsyncSession,
    *,
    include_resolved: bool = True,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Order], int]:
    filters = [Order.dispute_flagged.is_(True)]
    if not include_resolved: filters.append(Order.dispute_resolved_at.is_(None))

    count_stmt = select(func.count()).select_from(Order).where(*filters)
    count_result = await db.execute(count_stmt)
    total: int = count_result.scalar_one()

    stmt = (
        select(Order).where(*filters)
        .order_by(func.coalesce(Order.dispute_raised_at, Order.created_at).desc())
        .limit(limit).offset(offset)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all()), total

# ---------- Mutations ----------

async def resolve_dispute(
    db: AsyncSession,
    *,
    order_id: str,
    action: str,
    resolution_notes: str,
) -> Order:
    stmt = select(Order).where(Order.id == order_id).with_for_update()
    order = (await db.execute(stmt)).scalar_one_or_none()
    
    if not order or not order.dispute_flagged:
        raise NotADisputedOrderError(order_id=order_id)
    if order.dispute_resolved_at is not None:
        raise DisputeAlreadyResolvedError(order_id=order_id)

    # SAFETY CHECK: If the order was already completed (e.g., buyer confirmed receipt), 
    # the funds are already settled. Do not attempt wallet movements again.
    if order.status in (OrderStatus.DELIVERED, OrderStatus.COMPLETED):
        order.dispute_resolved_at = _now()
        order.dispute_resolution_notes = f"Auto-resolved (Funds already settled). Admin notes: {resolution_notes}"
        await db.commit()
        await db.refresh(order)
        return order

    if action == "refund_buyer":
        if order.rider_id and order.rider_payout:
            await wallet_service.reverse_pending(db, user_id=order.rider_id, amount=order.rider_payout, order_id=order.id)
        if order.agreed_price:
            await wallet_service.refund_to_buyer(db, user_id=order.buyer_id, amount=order.agreed_price, order_id=order.id)
        order.status = OrderStatus.FAILED

    elif action == "pay_rider":
        if order.rider_id and order.rider_payout:
            await wallet_service.release_pending(db, user_id=order.rider_id, amount=order.rider_payout, order_id=order.id)
        order.status = OrderStatus.COMPLETED

    order.dispute_resolved_at = _now()
    order.dispute_resolution_notes = resolution_notes
    await db.commit()
    await db.refresh(order)
    return order