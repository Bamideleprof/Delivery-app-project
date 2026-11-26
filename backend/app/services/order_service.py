"""
Order business logic — creation, negotiation, lifecycle, and delivery.

The state machine:

    REQUESTED → NEGOTIATING → AGREED → PAID → PICKED_UP → IN_TRANSIT
              → DELIVERED → COMPLETED

    Off-path: CANCELLED, FAILED, EXPIRED, REFUNDED, DISPUTED
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Final
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.exceptions import (
    AuthorizationError,
    BusinessRuleError,
    NotFoundError,
    ValidationError,
)
from app.models.order import (
    ConfirmationMethod,
    ItemSize,
    Order,
    OrderStatus,
)
from app.models.rider_profile import ApprovalStatus, RiderProfile
from app.models.user import User, UserRole
from app.models.message import Message, MessageType
from app.models.rating import Rating
from app.models.wallet_transaction import WalletTransactionType

from app.services import wallet_service, chat_service
from app.websockets.manager import manager
from app.schemas.message import MessageRead

settings = get_settings()
_CENT: Final[Decimal] = Decimal("0.01")
logger = logging.getLogger(__name__)

# ---------- Domain errors ----------

class OrderNotFoundError(NotFoundError):
    code: str = "order_not_found"
    def __init__(self, order_id: str) -> None:
        super().__init__(message="Order not found.", context={"order_id": order_id})

class OrderNotYoursError(AuthorizationError):
    code: str = "order_not_yours"

class InvalidOrderStateError(BusinessRuleError):
    code: str = "invalid_order_state"
    def __init__(self, action: str, current_status: OrderStatus) -> None:
        super().__init__(
            message=f"Cannot '{action}' from status '{current_status.value}'.",
            context={"action": action, "current_status": current_status.value},
        )

class RiderUnavailableError(BusinessRuleError):
    code: str = "rider_unavailable"

class RiderBusyError(BusinessRuleError):
    code: str = "rider_busy"

class OrderExpiredError(BusinessRuleError):
    code: str = "order_expired"

# ---------- Helpers ----------

def _now() -> datetime:
    """Timezone-aware UTC now (naive to match MySQL DATETIME columns)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

def hash_token(t: str) -> str:
    """Hash the 6-digit PIN so we never store the raw code in the database."""
    return hashlib.sha256(t.encode()).hexdigest()

async def _announce(
    db: AsyncSession,
    order: Order,
    *,
    actor_id: str,
    content: str,
) -> None:
    """Post a system message to the order's chat thread and broadcast it."""
    try:
        message = await chat_service.post_system_message(
            db, order=order, actor_id=actor_id, content=content,
        )
        payload = MessageRead.model_validate(message).model_dump(mode="json")
        await manager.broadcast(order.id, {"event": "system", "data": payload})
    except Exception:
        logger.exception("Failed to post system message for order %s", order.id)

def _compute_fees(agreed_price: Decimal) -> tuple[Decimal, Decimal]:
    """Compute (platform_fee, rider_payout) from an agreed price."""
    pct: Decimal = Decimal(settings.PLATFORM_COMMISSION_PERCENT)
    raw_fee: Decimal = agreed_price * pct / Decimal("100")
    platform_fee: Decimal = raw_fee.quantize(_CENT, rounding=ROUND_HALF_UP)
    rider_payout: Decimal = (agreed_price - platform_fee).quantize(_CENT)
    return platform_fee, rider_payout

async def _load_order(db: AsyncSession, order_id: str) -> Order:
    statement = select(Order).where(Order.id == order_id)
    result = await db.execute(statement)
    order: Order | None = result.scalar_one_or_none()
    if order is None:
        raise OrderNotFoundError(order_id=order_id)
    return order

async def _load_order_for_update(db: AsyncSession, order_id: str) -> Order:
    statement = select(Order).where(Order.id == order_id).with_for_update()
    result = await db.execute(statement)
    order: Order | None = result.scalar_one_or_none()
    if order is None:
        raise OrderNotFoundError(order_id=order_id)
    return order

def _assert_buyer(order: Order, user: User) -> None:
    if order.buyer_id != user.id:
        raise OrderNotYoursError("This order does not belong to you.")

def _assert_rider(order: Order, user: User) -> None:
    if order.rider_id != user.id:
        raise OrderNotYoursError("You are not the rider for this order.")

def _assert_status(order: Order, *allowed: OrderStatus, action: str) -> None:
    if order.status not in allowed:
        raise InvalidOrderStateError(action=action, current_status=order.status)

# ---------- Creation & Reads ----------

async def create_order(
    db: AsyncSession,
    buyer: User,
    *,
    pickup_address: str,
    pickup_lat: Decimal | None,
    pickup_lng: Decimal | None,
    pickup_contact_name: str | None,
    pickup_contact_phone: str | None,
    dropoff_address: str,
    dropoff_lat: Decimal | None,
    dropoff_lng: Decimal | None,
    recipient_name: str,
    recipient_phone: str,
    item_description: str,
    item_size: ItemSize,
    item_photo_url: str | None,
    special_notes: str | None,
    proposed_price: Decimal,
    scheduled_for: datetime | None = None, # ✅ ADDED
) -> Order:
    if buyer.role != UserRole.BUYER:
        raise AuthorizationError("Only buyers can create delivery orders.")

    now: datetime = _now()
    expires_at: datetime = now + timedelta(minutes=settings.ORDER_EXPIRY_MINUTES)

    order: Order = Order(
        buyer_id=buyer.id, pickup_address=pickup_address, pickup_lat=pickup_lat,
        pickup_lng=pickup_lng, pickup_contact_name=pickup_contact_name,
        pickup_contact_phone=pickup_contact_phone, dropoff_address=dropoff_address,
        dropoff_lat=dropoff_lat, dropoff_lng=dropoff_lng, recipient_name=recipient_name,
        recipient_phone=recipient_phone, item_description=item_description,
        item_size=item_size, item_photo_url=item_photo_url, special_notes=special_notes,
        proposed_price=proposed_price, status=OrderStatus.REQUESTED,
        confirmation_method=ConfirmationMethod.MANUAL, expires_at=expires_at,
        scheduled_for=scheduled_for, # ✅ ADDED
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)
    return order

async def get_order_for_user(db: AsyncSession, user: User, order_id: str) -> Order:
    order: Order = await _load_order(db, order_id)
    if user.role == UserRole.ADMIN: return order
    if user.role == UserRole.BUYER and order.buyer_id == user.id: return order
    if user.role == UserRole.RIDER and order.rider_id == user.id: return order
    raise OrderNotYoursError("You do not have access to this order.")

async def list_buyer_orders(db: AsyncSession, buyer: User, *, limit: int = 50) -> list[Order]:
    statement = select(Order).where(Order.buyer_id == buyer.id).order_by(Order.created_at.desc()).limit(limit)
    result = await db.execute(statement)
    return list(result.scalars().all())

async def list_rider_orders(db: AsyncSession, rider: User, *, limit: int = 50) -> list[Order]:
    statement = select(Order).where(Order.rider_id == rider.id).order_by(Order.created_at.desc()).limit(limit)
    result = await db.execute(statement)
    return list(result.scalars().all())

async def list_available_orders(db: AsyncSession, rider: User, *, limit: int = 20) -> list[Order]:
    now: datetime = _now()
    statement = (
        select(Order)
        .where(Order.status == OrderStatus.REQUESTED)
        .where((Order.expires_at.is_(None)) | (Order.expires_at > now))
        .order_by(Order.created_at.asc())
        .limit(limit)
    )
    result = await db.execute(statement)
    return list(result.scalars().all())

# ---------- Rider acceptance & Negotiation ----------

async def accept_order(db: AsyncSession, rider: User, rider_profile: RiderProfile, order_id: str) -> Order:
    if rider_profile.approval_status != ApprovalStatus.APPROVED:
        raise RiderUnavailableError("Your rider account is not approved.")

    order: Order = await _load_order_for_update(db, order_id)
    if order.status != OrderStatus.REQUESTED:
        raise InvalidOrderStateError(action="accept order", current_status=order.status)
    
    now: datetime = _now()
    if order.expires_at is not None and order.expires_at < now:
        order.status = OrderStatus.EXPIRED
        await db.commit()
        raise OrderExpiredError("This order has expired.")

    active_statuses: tuple[OrderStatus, ...] = (
        OrderStatus.NEGOTIATING, OrderStatus.AGREED, OrderStatus.PAID,
        OrderStatus.PICKED_UP, OrderStatus.IN_TRANSIT,
    )
    busy_stmt = select(Order.id).where(Order.rider_id == rider.id).where(Order.status.in_(active_statuses)).limit(1)
    busy_result = await db.execute(busy_stmt)
    if busy_result.scalar_one_or_none() is not None:
        raise RiderBusyError("You already have an active order.")

    order.rider_id = rider.id
    order.status = OrderStatus.NEGOTIATING
    order.accepted_at = now
    await db.commit()
    await db.refresh(order)
    
    await _announce(db, order, actor_id=rider.id, content=f"Rider accepted the order. Proposed price: ₦{order.proposed_price}")
    return order

async def propose_price(db: AsyncSession, user: User, order_id: str, *, amount: Decimal) -> Order:
    order: Order = await _load_order_for_update(db, order_id)
    if user.id not in (order.buyer_id, order.rider_id):
        raise OrderNotYoursError("You are not a party to this order.")
    _assert_status(order, OrderStatus.NEGOTIATING, action="propose price")

    order.proposed_price = amount
    await db.commit()
    await db.refresh(order)
    return order

async def accept_price(db: AsyncSession, user: User, order_id: str) -> Order:
    order: Order = await _load_order_for_update(db, order_id)
    if user.id not in (order.buyer_id, order.rider_id):
        raise OrderNotYoursError("You are not a party to this order.")
    _assert_status(order, OrderStatus.NEGOTIATING, action="accept price")

    agreed: Decimal = order.proposed_price
    platform_fee, rider_payout = _compute_fees(agreed)
    order.agreed_price = agreed
    order.platform_fee = platform_fee
    order.rider_payout = rider_payout
    order.status = OrderStatus.AGREED
    await db.commit()
    await db.refresh(order)
    
    await _announce(db, order, actor_id=user.id, content=f"Price agreed at ₦{order.agreed_price}. Platform fee: ₦{order.platform_fee}, rider receives ₦{order.rider_payout}.")
    return order

# ---------- Payment & Fulfilment ----------

async def mark_paid(db: AsyncSession, buyer: User, order_id: str) -> Order:
    order: Order = await _load_order_for_update(db, order_id)
    _assert_buyer(order, buyer)
    _assert_status(order, OrderStatus.AGREED, action="pay")

    if order.agreed_price is None or order.rider_id is None:
        raise ValidationError("Order is missing pricing or rider.")

    await wallet_service.debit_available(
        db, user_id=order.buyer_id, amount=order.agreed_price,
        tx_type=WalletTransactionType.ORDER_PAYMENT, order_id=order.id,
        description=f"Payment for order {order.order_code}",
    )
    await wallet_service.credit_pending(
        db, user_id=order.rider_id, amount=order.rider_payout or Decimal("0.00"),
        order_id=order.id, description=f"Pending earning for order {order.order_code}",
    )

    order.status = OrderStatus.PAID
    order.paid_at = _now()
    await db.commit()
    await db.refresh(order)
    
    await _announce(db, order, actor_id=buyer.id, content=f"Buyer paid ₦{order.agreed_price}. Rider can proceed with pickup.")
    return order

async def mark_picked_up(db: AsyncSession, rider: User, order_id: str) -> Order:
    order: Order = await _load_order_for_update(db, order_id)
    _assert_rider(order, rider)
    _assert_status(order, OrderStatus.PAID, action="mark picked up")
    
    order.status = OrderStatus.PICKED_UP
    order.picked_up_at = _now()
    await db.commit()
    await db.refresh(order)
    
    await _announce(db, order, actor_id=rider.id, content="Rider picked up the item.")
    return order

async def mark_in_transit(db: AsyncSession, rider: User, order_id: str) -> Order:
    order: Order = await _load_order_for_update(db, order_id)
    _assert_rider(order, rider)
    _assert_status(order, OrderStatus.PICKED_UP, action="mark in transit")
    
    order.status = OrderStatus.IN_TRANSIT
    order.in_transit_at = _now()
    await db.commit()
    await db.refresh(order)
    
    await _announce(db, order, actor_id=rider.id, content="Rider is on the way to the dropoff location.")
    return order

async def mark_arrived(
    db: AsyncSession,
    rider: User,
    order_id: str,
    *,
    photo_url: str | None = None,
) -> Order:
    order: Order = await _load_order_for_update(db, order_id)
    
    # Block completion if disputed
    if order.status == OrderStatus.DISPUTED:
        raise BusinessRuleError("Cannot complete delivery. This order is currently under dispute.")
    
    _assert_status(order, OrderStatus.IN_TRANSIT, action="mark arrived")
    order.rider_marked_arrived_at = _now()
    
    if photo_url:
        msg = Message(
            order_id=order.id, sender_id=rider.id, message_type=MessageType.IMAGE,
            content="Delivery Photo", attachment_url=photo_url
        )
        db.add(msg)

    await db.commit()
    await db.refresh(order)
    return order

# ---------- Confirmation ----------

async def _settle_delivery(db: AsyncSession, order: Order) -> None:
    if order.rider_id is None or order.rider_payout is None:
        raise ValidationError("Order is missing rider or payout.")

    await wallet_service.release_pending(
        db, user_id=order.rider_id, amount=order.rider_payout, order_id=order.id,
    )

async def confirm_manual(db: AsyncSession, buyer: User, order_id: str) -> Order:
    order: Order = await _load_order_for_update(db, order_id)
    _assert_buyer(order, buyer)
    
    # Block confirmation if disputed
    if order.status == OrderStatus.DISPUTED or order.dispute_flagged:
        raise BusinessRuleError("Cannot confirm delivery while a dispute is active.")
        
    _assert_status(order, OrderStatus.IN_TRANSIT, action="confirm delivery")
    
    if order.rider_marked_arrived_at is None:
        raise BusinessRuleError("Rider has not marked arrival yet — cannot confirm.")

    await _settle_delivery(db, order)

    now: datetime = _now()
    order.status = OrderStatus.DELIVERED
    order.confirmation_method = ConfirmationMethod.MANUAL
    order.buyer_confirmed_at = now
    order.delivered_at = now
    await db.commit()
    await db.refresh(order)
    
    await _announce(db, order, actor_id=buyer.id, content=f"Buyer confirmed receipt. Rider's ₦{order.rider_payout} has been released.")
    return order

# ✅ UPDATED: Hash-based QR/PIN confirmation with 5-attempt limit
async def confirm_qr(db: AsyncSession, rider: User, order_id: str, *, qr_token: str) -> Order:
    order: Order = await _load_order_for_update(db, order_id)
    _assert_rider(order, rider)
    
    # Block confirmation if disputed
    if order.status == OrderStatus.DISPUTED or order.dispute_flagged:
        raise BusinessRuleError("Cannot confirm delivery while a dispute is active.")
        
    _assert_status(order, OrderStatus.IN_TRANSIT, action="verify QR")

    # Check attempts limit
    if order.delivery_attempts >= 5:
        raise BusinessRuleError("Too many invalid attempts. Ask the buyer to refresh their code.")

    # Check expiration and existence
    if not order.delivery_token_hash or (order.delivery_token_expires and order.delivery_token_expires < _now()):
        raise ValidationError("This code has expired. Ask the buyer to generate a new one.")

    # Increment attempts
    order.delivery_attempts += 1

    # Verify hash
    if order.delivery_token_hash != hash_token(qr_token):
        await db.commit() # Save the incremented attempt
        raise ValidationError("Invalid code. Please try again.")

    # Success
    await _settle_delivery(db, order)

    now: datetime = _now()
    order.status = OrderStatus.DELIVERED
    order.confirmation_method = ConfirmationMethod.QR
    order.qr_verified_at = now
    order.delivered_at = now
    order.delivery_token_hash = None # Single use
    
    await db.commit()
    await db.refresh(order)
    
    await _announce(db, order, actor_id=rider.id, content=f"Delivery confirmed via secure code. Rider's ₦{order.rider_payout} has been released.")
    return order

# ---------- Cancellation & Disputes ----------

async def cancel_order(db: AsyncSession, user: User, order_id: str, *, reason: str) -> Order:
    order: Order = await _load_order_for_update(db, order_id)
    if user.id not in (order.buyer_id, order.rider_id):
        raise OrderNotYoursError("You are not a party to this order.")

    cancellable: tuple[OrderStatus, ...] = (
        OrderStatus.REQUESTED, OrderStatus.NEGOTIATING, OrderStatus.AGREED, OrderStatus.PAID,
    )
    if order.status not in cancellable:
        raise InvalidOrderStateError(action="cancel", current_status=order.status)

    now: datetime = _now()

    if order.status == OrderStatus.PAID:
        if order.agreed_price is not None:
            await wallet_service.refund_to_buyer(
                db, user_id=order.buyer_id, amount=order.agreed_price,
                order_id=order.id, description=f"Refund for cancelled order {order.order_code}",
            )
        if order.rider_id is not None and order.rider_payout is not None:
            await wallet_service.reverse_pending(
                db, user_id=order.rider_id, amount=order.rider_payout,
                order_id=order.id, description=f"Order {order.order_code} cancelled after payment.",
            )
        order.status = OrderStatus.REFUNDED
    else:
        order.status = OrderStatus.CANCELLED

    order.cancellation_reason = reason
    order.cancelled_by = user.id
    order.cancelled_at = now

    if order.rider_id is not None:
        rider_profile_stmt = select(RiderProfile).where(RiderProfile.user_id == order.rider_id)
        rp_result = await db.execute(rider_profile_stmt)
        profile: RiderProfile | None = rp_result.scalar_one_or_none()
        if profile is not None:
            profile.is_available = True

    await db.commit()
    await db.refresh(order)
    await _announce(db, order, actor_id=user.id, content=f"Order cancelled. Reason: {reason}")
    return order

async def raise_dispute(db: AsyncSession, user: User, order_id: str, *, reason: str) -> Order:
    order: Order = await _load_order_for_update(db, order_id)
    
    if user.id not in (order.buyer_id, order.rider_id):
        raise OrderNotYoursError("You are not a party to this order.")

    disputable: tuple[OrderStatus, ...] = (
        OrderStatus.PAID, OrderStatus.PICKED_UP, OrderStatus.IN_TRANSIT, OrderStatus.DISPUTED
    )
    if order.status not in disputable:
        raise InvalidOrderStateError(action="dispute", current_status=order.status)
        
    if order.status == OrderStatus.DISPUTED:
        role_label = "RIDER" if user.id == order.rider_id else "CUSTOMER"
        order.dispute_reason = f"{order.dispute_reason}\n\n[{role_label} ADDED]: {reason}"
    else:
        # First person to file the dispute
        order.status = OrderStatus.DISPUTED
        order.dispute_flagged = True
        order.dispute_reason = reason
        order.dispute_raised_at = _now()
        
    await db.commit()
    await db.refresh(order)
    await _announce(db, order, actor_id=user.id, content=f"Update on issue: {reason}. Order remains under review.")
    return order

async def rate_rider(db: AsyncSession, buyer: User, order_id: str, *, score: int, comment: str | None) -> None:
    order: Order = await _load_order(db, order_id)
    _assert_buyer(order, buyer)

    if order.status not in (OrderStatus.DELIVERED, OrderStatus.COMPLETED):
        raise BusinessRuleError("You can only rate completed deliveries.")
    if order.rider_id is None:
        raise BusinessRuleError("This order has no rider.")

    existing = await db.execute(select(Rating).where(Rating.order_id == order.id))
    if existing.scalar_one_or_none():
        raise BusinessRuleError("You have already rated this delivery.")

    rating = Rating(order_id=order.id, rated_by=buyer.id, rated_user=order.rider_id, score=score, comment=comment)
    db.add(rating)

    profile_stmt = select(RiderProfile).where(RiderProfile.user_id == order.rider_id).with_for_update()
    profile = (await db.execute(profile_stmt)).scalar_one()

    total_score = (float(profile.rating_avg) * profile.total_trips) + score
    profile.total_trips += 1
    profile.rating_avg = round(total_score / profile.total_trips, 2)

    order.is_rated = True 
    await db.commit()