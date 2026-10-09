"""
Order routes.

Prefix: /{API_VERSION}/orders

Buyer-facing:
    POST   /orders                          create delivery request
    GET    /orders                          list my orders
    GET    /orders/{id}                     get one (with QR if buyer)
    POST   /orders/{id}/propose-price       propose new price
    POST   /orders/{id}/accept-price        agree on current price
    POST   /orders/{id}/pay                 pay from wallet
    POST   /orders/{id}/confirm             confirm receipt (manual)
    POST   /orders/{id}/dispute             raise dispute
    POST   /orders/{id}/cancel              cancel order

Rider-facing:
    GET    /orders/available                list unclaimed orders
    GET    /orders/rider                    list my accepted orders
    POST   /orders/{id}/accept              accept an order
    POST   /orders/{id}/picked-up           mark picked up
    POST   /orders/{id}/in-transit          mark in transit
    POST   /orders/{id}/rider-arrived       mark arrived at dropoff
    POST   /orders/{id}/verify-qr           scan buyer's QR
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_current_rider,
    get_current_user,
    require_buyer,
)
from app.database import get_db
from app.models.order import Order
from app.models.rider_profile import RiderProfile
from app.models.user import User
from app.schemas.order import (
    MarkArrivedRequest,
    OrderAvailableRead,
    OrderCancelRequest,
    OrderCreateRequest,
    OrderDisputeRequest,
    OrderRead,
    OrderReadWithQR,
    PriceProposeRequest,
    QRConfirmRequest,
)
from app.services import order_service

router: APIRouter = APIRouter(prefix="/orders", tags=["orders"])


# ---------- Buyer routes ----------

@router.post(
    "",
    response_model=OrderReadWithQR,
    status_code=status.HTTP_201_CREATED,
    summary="Create a delivery request.",
)
async def create_order_endpoint(
    payload: OrderCreateRequest,
    buyer: Annotated[User, Depends(require_buyer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderReadWithQR:
    order: Order = await order_service.create_order(
        db,
        buyer,
        pickup_address=payload.pickup_address,
        pickup_lat=payload.pickup_lat,
        pickup_lng=payload.pickup_lng,
        pickup_contact_name=payload.pickup_contact_name,
        pickup_contact_phone=payload.pickup_contact_phone,
        dropoff_address=payload.dropoff_address,
        dropoff_lat=payload.dropoff_lat,
        dropoff_lng=payload.dropoff_lng,
        recipient_name=payload.recipient_name,
        recipient_phone=payload.recipient_phone,
        item_description=payload.item_description,
        item_size=payload.item_size,
        item_photo_url=payload.item_photo_url,
        special_notes=payload.special_notes,
        proposed_price=payload.proposed_price,
    )
    return OrderReadWithQR.model_validate(order)


@router.get(
    "",
    response_model=list[OrderRead],
    summary="List the current buyer's orders.",
)
async def list_my_orders_endpoint(
    buyer: Annotated[User, Depends(require_buyer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[OrderRead]:
    orders: list[Order] = await order_service.list_buyer_orders(db, buyer)
    return [OrderRead.model_validate(o) for o in orders]


@router.get(
    "/{order_id}",
    summary="Get one order (with QR if you are the buyer).",
)
async def get_order_endpoint(
    order_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    order: Order = await order_service.get_order_for_user(db, user, order_id)
    # Buyer sees the QR token; everyone else gets the safe shape.
    if user.id == order.buyer_id:
        return OrderReadWithQR.model_validate(order)
    return OrderRead.model_validate(order)


@router.post(
    "/{order_id}/propose-price",
    response_model=OrderRead,
    summary="Propose a new price (buyer or rider).",
)
async def propose_price_endpoint(
    order_id: str,
    payload: PriceProposeRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    order: Order = await order_service.propose_price(
        db, user, order_id, amount=payload.amount
    )
    return OrderRead.model_validate(order)


@router.post(
    "/{order_id}/accept-price",
    response_model=OrderRead,
    summary="Agree on the current proposed price.",
)
async def accept_price_endpoint(
    order_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    order: Order = await order_service.accept_price(db, user, order_id)
    return OrderRead.model_validate(order)


@router.post(
    "/{order_id}/pay",
    response_model=OrderRead,
    summary="Pay for the order from wallet balance.",
)
async def pay_order_endpoint(
    order_id: str,
    buyer: Annotated[User, Depends(require_buyer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    order: Order = await order_service.mark_paid(db, buyer, order_id)
    return OrderRead.model_validate(order)


@router.post(
    "/{order_id}/confirm",
    response_model=OrderRead,
    summary="Confirm delivery receipt (buyer, manual).",
)
async def confirm_manual_endpoint(
    order_id: str,
    buyer: Annotated[User, Depends(require_buyer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    order: Order = await order_service.confirm_manual(db, buyer, order_id)
    return OrderRead.model_validate(order)


@router.post(
    "/{order_id}/dispute",
    response_model=OrderRead,
    summary="Raise a dispute (buyer).",
)
async def raise_dispute_endpoint(
    order_id: str,
    payload: OrderDisputeRequest,
    buyer: Annotated[User, Depends(require_buyer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    order: Order = await order_service.raise_dispute(
        db, buyer, order_id, reason=payload.reason
    )
    return OrderRead.model_validate(order)


@router.post(
    "/{order_id}/cancel",
    response_model=OrderRead,
    summary="Cancel an order (buyer or rider).",
)
async def cancel_order_endpoint(
    order_id: str,
    payload: OrderCancelRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    order: Order = await order_service.cancel_order(
        db, user, order_id, reason=payload.reason
    )
    return OrderRead.model_validate(order)


# ---------- Rider routes ----------

@router.get(
    "/available",
    response_model=list[OrderAvailableRead],
    summary="List unclaimed orders (riders).",
)
async def list_available_orders_endpoint(
    rider_and_profile: Annotated[
        tuple[User, RiderProfile], Depends(get_current_rider)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[OrderAvailableRead]:
    rider, _ = rider_and_profile
    orders: list[Order] = await order_service.list_available_orders(db, rider)
    return [OrderAvailableRead.model_validate(o) for o in orders]


@router.get(
    "/rider",
    response_model=list[OrderRead],
    summary="List orders this rider has accepted.",
)
async def list_rider_orders_endpoint(
    rider_and_profile: Annotated[
        tuple[User, RiderProfile], Depends(get_current_rider)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[OrderRead]:
    rider, _ = rider_and_profile
    orders: list[Order] = await order_service.list_rider_orders(db, rider)
    return [OrderRead.model_validate(o) for o in orders]


@router.post(
    "/{order_id}/accept",
    response_model=OrderRead,
    summary="Accept an order (rider).",
)
async def accept_order_endpoint(
    order_id: str,
    rider_and_profile: Annotated[
        tuple[User, RiderProfile], Depends(get_current_rider)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    rider, profile = rider_and_profile
    order: Order = await order_service.accept_order(
        db, rider, profile, order_id
    )
    return OrderRead.model_validate(order)


@router.post(
    "/{order_id}/picked-up",
    response_model=OrderRead,
    summary="Mark order picked up (rider).",
)
async def mark_picked_up_endpoint(
    order_id: str,
    rider_and_profile: Annotated[
        tuple[User, RiderProfile], Depends(get_current_rider)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    rider, _ = rider_and_profile
    order: Order = await order_service.mark_picked_up(db, rider, order_id)
    return OrderRead.model_validate(order)


@router.post(
    "/{order_id}/in-transit",
    response_model=OrderRead,
    summary="Mark order in transit (rider).",
)
async def mark_in_transit_endpoint(
    order_id: str,
    rider_and_profile: Annotated[
        tuple[User, RiderProfile], Depends(get_current_rider)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    rider, _ = rider_and_profile
    order: Order = await order_service.mark_in_transit(db, rider, order_id)
    return OrderRead.model_validate(order)


@router.post(
    "/{order_id}/rider-arrived",
    response_model=OrderRead,
    summary="Mark arrival at dropoff (rider).",
)
async def mark_arrived_endpoint(
    order_id: str,
    payload: MarkArrivedRequest,
    rider_and_profile: Annotated[
        tuple[User, RiderProfile], Depends(get_current_rider)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    rider, _ = rider_and_profile
    order: Order = await order_service.mark_arrived(
        db, rider, order_id, photo_url=payload.photo_url
    )
    return OrderRead.model_validate(order)


@router.post(
    "/{order_id}/verify-qr",
    response_model=OrderRead,
    summary="Verify delivery via QR token (rider).",
)
async def verify_qr_endpoint(
    order_id: str,
    payload: QRConfirmRequest,
    rider_and_profile: Annotated[
        tuple[User, RiderProfile], Depends(get_current_rider)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    rider, _ = rider_and_profile
    order: Order = await order_service.confirm_qr(
        db, rider, order_id, qr_token=payload.qr_token
    )
    return OrderRead.model_validate(order)