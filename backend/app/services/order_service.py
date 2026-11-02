"""
Order business logic — creation, negotiation, lifecycle, and delivery.

The state machine:

    REQUESTED → NEGOTIATING → AGREED → PAID → PICKED_UP → IN_TRANSIT
              → DELIVERED → COMPLETED

    Off-path: CANCELLED, FAILED, EXPIRED, REFUNDED

Money movements happen at exactly two points:
    - PAID:      debit buyer available, credit rider pending
    - DELIVERED: release rider pending → available

Refunds (on cancel-after-paid or dispute) reverse both movements.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Final
from app.schemas.message import MessageRead
from app.models.message import Message, MessageType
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
from app.services import wallet_service
from app.models.wallet_transaction import WalletTransactionType
import logging
from app.services import chat_service
from app.websockets.manager import manager
from app.models.rating import Rating
from app.models.rider_profile import RiderProfile


settings = get_settings()

_CENT: Final[Decimal] = Decimal("0.01")

logger = logging.getLogger(__name__)

# ---------- Domain errors ----------

class OrderNotFoundError(NotFoundError):
    """Raised when an order does not exist."""

    code: str = "order_not_found"

    def __init__(self, order_id: str) -> None:
        super().__init__(
            message="Order not found.",
            context={"order_id": order_id},
        )


class OrderNotYoursError(AuthorizationError):
    """Raised when a user tries to act on an order they don't own."""

    code: str = "order_not_yours"


class InvalidOrderStateError(BusinessRuleError):
    """Raised when an action is not allowed from the order's current status."""

    code: str = "invalid_order_state"

    def __init__(self, action: str, current_status: OrderStatus) -> None:
        super().__init__(
            message=f"Cannot '{action}' from status '{current_status.value}'.",
            context={
                "action": action,
                "current_status": current_status.value,
            },
        )


class RiderUnavailableError(BusinessRuleError):
    """Raised when a rider tries to accept an order while not available."""

    code: str = "rider_unavailable"


class RiderBusyError(BusinessRuleError):
    """Raised when a rider tries to accept while already on an active order."""

    code: str = "rider_busy"


class OrderExpiredError(BusinessRuleError):
    """Raised when acting on an order whose expiry has passed."""

    code: str = "order_expired"


# ---------- Helpers ----------

def _now() -> datetime:
    """Timezone-aware UTC now (naive to match MySQL DATETIME columns)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def _announce(
    db: AsyncSession,
    order: Order,
    *,
    actor_id: str,
    content: str,
) -> None:
    """
    Post a system message to the order's chat thread and broadcast it.

    Called after every state transition. Failures are logged but never
    bubble up — the state change already succeeded; a missing
    announcement should not roll it back.
    """
    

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
            "Failed to post system message for order %s", order.id
        )

def _compute_fees(agreed_price: Decimal) -> tuple[Decimal, Decimal]:
    """
    Compute (platform_fee, rider_payout) from an agreed price.

    Commission uses settings.PLATFORM_COMMISSION_PERCENT (integer).
    """
    pct: Decimal = Decimal(settings.PLATFORM_COMMISSION_PERCENT)
    raw_fee: Decimal = agreed_price * pct / Decimal("100")
    platform_fee: Decimal = raw_fee.quantize(_CENT, rounding=ROUND_HALF_UP)
    rider_payout: Decimal = (agreed_price - platform_fee).quantize(_CENT)
    return platform_fee, rider_payout


async def _load_order(db: AsyncSession, order_id: str) -> Order:
    """Load an order by id, or raise OrderNotFoundError."""
    statement = select(Order).where(Order.id == order_id)
    result = await db.execute(statement)
    order: Order | None = result.scalar_one_or_none()
    if order is None:
        raise OrderNotFoundError(order_id=order_id)
    return order


async def _load_order_for_update(db: AsyncSession, order_id: str) -> Order:
    """Load an order with a row lock for state transitions."""
    statement = (
        select(Order).where(Order.id == order_id).with_for_update()
    )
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


# ---------- Creation ----------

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
) -> Order:
    """
    Create a new delivery request.

    Sets `expires_at` from settings.ORDER_EXPIRY_MINUTES so unaccepted
    orders are auto-expired by a background worker.
    """
    if buyer.role != UserRole.BUYER:
        raise AuthorizationError("Only buyers can create delivery orders.")

    now: datetime = _now()
    expires_at: datetime = now + timedelta(minutes=settings.ORDER_EXPIRY_MINUTES)

    order: Order = Order(
        buyer_id=buyer.id,
        pickup_address=pickup_address,
        pickup_lat=pickup_lat,
        pickup_lng=pickup_lng,
        pickup_contact_name=pickup_contact_name,
        pickup_contact_phone=pickup_contact_phone,
        dropoff_address=dropoff_address,
        dropoff_lat=dropoff_lat,
        dropoff_lng=dropoff_lng,
        recipient_name=recipient_name,
        recipient_phone=recipient_phone,
        item_description=item_description,
        item_size=item_size,
        item_photo_url=item_photo_url,
        special_notes=special_notes,
        proposed_price=proposed_price,
        status=OrderStatus.REQUESTED,
        confirmation_method=ConfirmationMethod.MANUAL,
        expires_at=expires_at,
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)
    return order


# ---------- Reads ----------

async def get_order_for_user(
    db: AsyncSession,
    user: User,
    order_id: str,
) -> Order:
    """
    Load an order and enforce visibility rules.

    Buyers see their own. Riders see orders they've accepted. Admins
    see everything.
    """
    order: Order = await _load_order(db, order_id)
    if user.role == UserRole.ADMIN:
        return order
    if user.role == UserRole.BUYER and order.buyer_id == user.id:
        return order
    if user.role == UserRole.RIDER and order.rider_id == user.id:
        return order
    raise OrderNotYoursError("You do not have access to this order.")


async def list_buyer_orders(
    db: AsyncSession,
    buyer: User,
    *,
    limit: int = 50,
) -> list[Order]:
    """Return the buyer's most recent orders, newest first."""
    statement = (
        select(Order)
        .where(Order.buyer_id == buyer.id)
        .order_by(Order.created_at.desc())
        .limit(limit)
    )
    result = await db.execute(statement)
    return list(result.scalars().all())


async def list_rider_orders(
    db: AsyncSession,
    rider: User,
    *,
    limit: int = 50,
) -> list[Order]:
    """Return the rider's most recent accepted orders, newest first."""
    statement = (
        select(Order)
        .where(Order.rider_id == rider.id)
        .order_by(Order.created_at.desc())
        .limit(limit)
    )
    result = await db.execute(statement)
    return list(result.scalars().all())


async def list_available_orders(
    db: AsyncSession,
    rider: User,
    *,
    limit: int = 20,
) -> list[Order]:
    """
    Return orders that are REQUESTED and not yet expired.

    Riders use this as their "incoming order feed".
    """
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


# ---------- Rider acceptance ----------

async def accept_order(
    db: AsyncSession,
    rider: User,
    rider_profile: RiderProfile,
    order_id: str,
) -> Order:
    """
    Rider accepts a requested order → status NEGOTIATING.

    Checks:
        - Rider is approved.
        - Rider has no other active order.
        - Order is still REQUESTED and not expired.
    """
    if rider_profile.approval_status != ApprovalStatus.APPROVED:
        raise RiderUnavailableError("Your rider account is not approved.")

    order: Order = await _load_order_for_update(db, order_id)

    if order.status != OrderStatus.REQUESTED:
        raise InvalidOrderStateError(
            action="accept order", current_status=order.status
        )
    now: datetime = _now()
    if order.expires_at is not None and order.expires_at < now:
        order.status = OrderStatus.EXPIRED
        await db.commit()
        raise OrderExpiredError("This order has expired.")

    # Ensure the rider has no other active order
    active_statuses: tuple[OrderStatus, ...] = (
        OrderStatus.NEGOTIATING,
        OrderStatus.AGREED,
        OrderStatus.PAID,
        OrderStatus.PICKED_UP,
        OrderStatus.IN_TRANSIT,
    )
    busy_stmt = (
        select(Order.id)
        .where(Order.rider_id == rider.id)
        .where(Order.status.in_(active_statuses))
        .limit(1)
    )
    busy_result = await db.execute(busy_stmt)
    if busy_result.scalar_one_or_none() is not None:
        raise RiderBusyError("You already have an active order.")

    order.rider_id = rider.id
    order.status = OrderStatus.NEGOTIATING
    order.accepted_at = now
    await db.commit()
    await db.refresh(order)
    await _announce(
        db,
        order,
        actor_id=rider.id,
        content=f"Rider accepted the order. Proposed price: ₦{order.proposed_price}",
    )
    return order
    


# ---------- Price negotiation ----------

async def propose_price(
    db: AsyncSession,
    user: User,
    order_id: str,
    *,
    amount: Decimal,
) -> Order:
    """
    Set `proposed_price` to a new value while in NEGOTIATING.

    Either party can propose. Once both agree, `accept_price` locks it in.
    """
    order: Order = await _load_order_for_update(db, order_id)
    if user.id not in (order.buyer_id, order.rider_id):
        raise OrderNotYoursError("You are not a party to this order.")
    _assert_status(order, OrderStatus.NEGOTIATING, action="propose price")

    order.proposed_price = amount
    await db.commit()
    await db.refresh(order)
    return order


async def accept_price(
    db: AsyncSession,
    user: User,
    order_id: str,
) -> Order:
    """
    Lock in the current `proposed_price` → status AGREED.

    Computes and stores `platform_fee` and `rider_payout` at this point.
    """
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
    await _announce(
        db,
        order,
        actor_id=user.id,
        content=(
            f"Price agreed at ₦{order.agreed_price}. "
            f"Platform fee: ₦{order.platform_fee}, "
            f"rider receives ₦{order.rider_payout}."
        ),
    )
    return order


# ---------- Payment ----------

async def mark_paid(
    db: AsyncSession,
    buyer: User,
    order_id: str,
) -> Order:
    """
    Buyer pays the agreed price from their wallet → status PAID.

    Wallet movements:
        - Buyer: available -= agreed_price (ORDER_PAYMENT)
        - Rider: pending   += rider_payout  (TRIP_PENDING)

    Platform fee stays in the platform's own accounting (not in any
    user wallet).
    """
    order: Order = await _load_order_for_update(db, order_id)
    _assert_buyer(order, buyer)
    _assert_status(order, OrderStatus.AGREED, action="pay")

    if order.agreed_price is None or order.rider_id is None:
        raise ValidationError("Order is missing pricing or rider.")

    # Debit buyer
    await wallet_service.debit_available(
        db,
        user_id=order.buyer_id,
        amount=order.agreed_price,
        tx_type=WalletTransactionType.ORDER_PAYMENT,
        order_id=order.id,
        description=f"Payment for order {order.order_code}",
    )

    # Credit rider's pending balance
    await wallet_service.credit_pending(
        db,
        user_id=order.rider_id,
        amount=order.rider_payout or Decimal("0.00"),
        order_id=order.id,
        description=f"Pending earning for order {order.order_code}",
    )

    order.status = OrderStatus.PAID
    order.paid_at = _now()
    await db.commit()
    await db.refresh(order)
    await _announce(
        db,
        order,
        actor_id=buyer.id,
        content=f"Buyer paid ₦{order.agreed_price}. Rider can proceed with pickup.",
    )
    return order


# ---------- Fulfilment ----------

async def mark_picked_up(
    db: AsyncSession,
    rider: User,
    order_id: str,
) -> Order:
    """Rider confirms pickup → status PICKED_UP."""
    order: Order = await _load_order_for_update(db, order_id)
    _assert_rider(order, rider)
    _assert_status(order, OrderStatus.PAID, action="mark picked up")
    order.status = OrderStatus.PICKED_UP
    order.picked_up_at = _now()
    await db.commit()
    await db.refresh(order)
    await _announce(
        db,
        order,
        actor_id=rider.id,
        content="Rider picked up the item.",
    )
    return order



async def mark_in_transit(
    db: AsyncSession,
    rider: User,
    order_id: str,
) -> Order:
    """Rider is en route → status IN_TRANSIT."""
    order: Order = await _load_order_for_update(db, order_id)
    _assert_rider(order, rider)
    _assert_status(order, OrderStatus.PICKED_UP, action="mark in transit")
    order.status = OrderStatus.IN_TRANSIT
    order.in_transit_at = _now()
    await db.commit()
    await db.refresh(order)
    await _announce(
        db,
        order,
        actor_id=rider.id,
        content="Rider is on the way to the dropoff location.",
    )
    return order

# photo of the delivered products will be sent to chat

async def mark_arrived(
    db: AsyncSession,
    rider: User,
    order_id: str,
    *,
    photo_url: str | None = None,
) -> Order:
    order: Order = await _load_order_for_update(db, order_id)
    _assert_rider(order, rider)
    _assert_status(order, OrderStatus.IN_TRANSIT, action="mark arrived")
    
    order.rider_marked_arrived_at = _now()
    
    # If a photo was provided, save it to the chat as an image message
    if photo_url:
        msg = Message(
            order_id=order.id,
            sender_id=rider.id,
            message_type=MessageType.IMAGE,
            content="Delivery Photo",
            attachment_url=photo_url
        )
        db.add(msg)

    await db.commit()
    await db.refresh(order)
    return order



# ---------- Delivery confirmation ----------

async def _settle_delivery(db: AsyncSession, order: Order) -> None:
    """
    Common settlement path for both confirmation methods.

    Releases the rider's pending balance → available. Assumes the order
    is already in a deliverable state.
    """
    if order.rider_id is None or order.rider_payout is None:
        raise ValidationError("Order is missing rider or payout.")

    await wallet_service.release_pending(
        db,
        user_id=order.rider_id,
        amount=order.rider_payout,
        order_id=order.id,
    )


async def confirm_manual(
    db: AsyncSession,
    buyer: User,
    order_id: str,
) -> Order:
    """
    Buyer confirms receipt → status DELIVERED, rider gets paid.

    Only allowed after the rider has marked arrival.
    """
    order: Order = await _load_order_for_update(db, order_id)
    _assert_buyer(order, buyer)
    _assert_status(
        order,
        OrderStatus.IN_TRANSIT,
        action="confirm delivery",
    )
    if order.rider_marked_arrived_at is None:
        raise BusinessRuleError(
            "Rider has not marked arrival yet — cannot confirm."
        )

    await _settle_delivery(db, order)

    now: datetime = _now()
    order.status = OrderStatus.DELIVERED
    order.confirmation_method = ConfirmationMethod.MANUAL
    order.buyer_confirmed_at = now
    order.delivered_at = now
    await db.commit()
    await db.refresh(order)
    await _announce(
        db,
        order,
        actor_id=buyer.id,
        content=(
            f"Buyer confirmed receipt. "
            f"Rider's ₦{order.rider_payout} has been released."
        ),
    )
    return order


async def confirm_qr(
    db: AsyncSession,
    rider: User,
    order_id: str,
    *,
    qr_token: str,
) -> Order:
    """
    Rider scans the buyer's QR → status DELIVERED.

    The token must match the order's `delivery_qr_token` exactly.
    """
    order: Order = await _load_order_for_update(db, order_id)
    _assert_rider(order, rider)
    _assert_status(
        order,
        OrderStatus.IN_TRANSIT,
        action="verify QR",
    )

    if order.delivery_qr_token is None or qr_token != order.delivery_qr_token:
        raise ValidationError("Invalid QR token.")

    await _settle_delivery(db, order)

    now: datetime = _now()
    order.status = OrderStatus.DELIVERED
    order.confirmation_method = ConfirmationMethod.QR
    order.qr_verified_at = now
    order.delivered_at = now
    await db.commit()
    await db.refresh(order)
    await _announce(
        db,
        order,
        actor_id=rider.id,
        content=(
            f"Delivery confirmed via QR. "
            f"Rider's ₦{order.rider_payout} has been released."
        ),
    )
    return order


# ---------- Cancellation ----------

async def cancel_order(
    db: AsyncSession,
    user: User,
    order_id: str,
    *,
    reason: str,
) -> Order:
    """
    Cancel an order.

    Rules:
        - Allowed before payment (REQUESTED/NEGOTIATING/AGREED).
        - After PAID, refunds the buyer's wallet and reverses the
          rider's pending credit.
        - After PICKED_UP, cannot be cancelled directly — the buyer
          must raise a dispute instead.
    """
    order: Order = await _load_order_for_update(db, order_id)

    if user.id not in (order.buyer_id, order.rider_id):
        raise OrderNotYoursError("You are not a party to this order.")

    cancellable: tuple[OrderStatus, ...] = (
        OrderStatus.REQUESTED,
        OrderStatus.NEGOTIATING,
        OrderStatus.AGREED,
        OrderStatus.PAID,
    )
    if order.status not in cancellable:
        raise InvalidOrderStateError(
            action="cancel", current_status=order.status
        )

    now: datetime = _now()

    if order.status == OrderStatus.PAID:
        # Refund buyer, reverse rider's pending credit
        if order.agreed_price is not None:
            await wallet_service.refund_to_buyer(
                db,
                user_id=order.buyer_id,
                amount=order.agreed_price,
                order_id=order.id,
                description=f"Refund for cancelled order {order.order_code}",
            )
        if order.rider_id is not None and order.rider_payout is not None:
            await wallet_service.reverse_pending(
                db,
                user_id=order.rider_id,
                amount=order.rider_payout,
                order_id=order.id,
                description=(
                    f"Order {order.order_code} cancelled after payment."
                ),
            )
        order.status = OrderStatus.REFUNDED
    else:
        order.status = OrderStatus.CANCELLED

    order.cancellation_reason = reason
    order.cancelled_by = user.id
    order.cancelled_at = now

    # Free the rider if applicable
    if order.rider_id is not None:
        rider_profile_stmt = select(RiderProfile).where(
            RiderProfile.user_id == order.rider_id
        )
        rp_result = await db.execute(rider_profile_stmt)
        profile: RiderProfile | None = rp_result.scalar_one_or_none()
        if profile is not None:
            profile.is_available = True

    await db.commit()
    await db.refresh(order)
    await _announce(
        db,
        order,
        actor_id=user.id,
        content=(
            f"Order cancelled. Reason: {reason}"
        ),
    )
    return order
    


# ---------- Dispute ----------

async def raise_dispute(
    db: AsyncSession,
    user: User, # Can be buyer OR rider now
    order_id: str,
    *,
    reason: str,
) -> Order:
    
    order: Order = await _load_order_for_update(db, order_id)
    
    # Allow both buyer and rider to raise a dispute
    if user.id not in (order.buyer_id, order.rider_id):
        raise OrderNotYoursError("You are not a party to this order.")

    # Allow disputing from active states OR if it's already disputed
    disputable: tuple[OrderStatus, ...] = (
        OrderStatus.PAID,
        OrderStatus.PICKED_UP,
        OrderStatus.IN_TRANSIT,
        OrderStatus.DISPUTED
    )
    if order.status not in disputable:
        raise InvalidOrderStateError(
            action="dispute", current_status=order.status
        )
        
    # Check if this user is appending to an existing dispute
    if order.status == OrderStatus.DISPUTED:
        role_label = "RIDER" if user.id == order.rider_id else "CUSTOMER"
        order.dispute_reason = f"{order.dispute_reason}\n\n[{role_label} ADDED]: {reason}"
    else:
    # First person to file the dispute
        order.status == OrderStatus.DISPUTED
        order.dispute_flagged = True
        order.dispute_reason = reason
        order.dispute_raised_at = _now()
        
    await db.commit()
    await db.refresh(order)
    
    await _announce(db, order, actor_id=user.id, content=f"Update on issue: {reason}. Order remains under review.")
    return order

async def rate_rider(
        db: AsyncSession,
        buyer: User,
        order_id: str,
        *,
        score: int,
        comment: str | None,
) -> None:
        
        order: Order = await _load_order(db, order_id)
        _assert_buyer(order, buyer)
    
        if order.status not in (OrderStatus.DELIVERED, OrderStatus.COMPLETED):
            raise BusinessRuleError("You can only rate completed deliveries.")
        if order.rider_id is None:
            raise BusinessRuleError("This order has no rider.")

        # Check if already rated
        existing = await db.execute(select(Rating).where(Rating.order_id == order.id))
        
        if existing.scalar_one_or_none():
            raise BusinessRuleError("You have already rated this delivery.")

        # 1. Save Rating
        rating = Rating(
            order_id=order.id, rated_by=buyer.id, rated_user=order.rider_id,
            score=score, comment=comment
        )
        db.add(rating)

        # 2. Update Rider's Average
        profile_stmt = select(RiderProfile).where(RiderProfile.user_id == order.rider_id).with_for_update()
        profile = (await db.execute(profile_stmt)).scalar_one()
    
        total_score = (float(profile.rating_avg) * profile.total_trips) + score
        profile.total_trips += 1
        profile.rating_avg = round(total_score / profile.total_trips, 2)

        await db.commit()
        
        order.is_rated = True # <-- ADD THIS
        await db.commit()