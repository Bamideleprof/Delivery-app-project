"""
Order routes.

Prefix: /{API_VERSION}/orders

Route ordering matters: static paths (/available, /rider) MUST be
declared BEFORE the parametrised path (/{order_id}), otherwise FastAPI
matches "/available" against "/{order_id}" and treats it as an id.
"""

import httpx
from typing import Annotated
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from pydantic import BaseModel

from fastapi import APIRouter, Depends, status, UploadFile, File, Request, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.services import cloudinary_service, order_service
from app.api.deps import (
    get_current_rider,
    get_current_user,
    require_buyer,
)
from app.database import get_db
from app.models.order import Order, OrderStatus
from app.models.rider_profile import RiderProfile
from app.models.user import User
from app.schemas.order import (
    OrderAvailableRead,
    OrderCancelRequest,
    OrderCreateRequest,
    OrderDisputeRequest,
    OrderRead,
    OrderReadWithQR,
    PriceProposeRequest,
    QRConfirmRequest,
    RateOrderRequest,
)
from app.core.limiter import limiter


router: APIRouter = APIRouter(prefix="/orders", tags=["orders"])


# =====================================================================
# STATIC ROUTES — must come first
# =====================================================================

@router.post(
    "",
    response_model=OrderReadWithQR,
    status_code=status.HTTP_201_CREATED,
    summary="Create a delivery request (buyer).",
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
        scheduled_for=payload.scheduled_for,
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


# =====================================================================
# PARAMETRISED ROUTES — must come after all static routes
# =====================================================================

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
    summary="Pay for the order from wallet balance (buyer).",
)
async def pay_order_endpoint(
    order_id: str,
    buyer: Annotated[User, Depends(require_buyer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    order: Order = await order_service.mark_paid(db, buyer, order_id)
    return OrderRead.model_validate(order)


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
@limiter.limit("30/minute")
async def mark_arrived_endpoint(
    request: Request, 
    order_id: str,
    rider_and_profile: Annotated[
        tuple[User, RiderProfile], Depends(get_current_rider)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile | None = File(default=None),
) -> OrderRead:
    rider, _ = rider_and_profile
    
    photo_url = None
    if file:
        image_bytes = await file.read()
        photo_url = await cloudinary_service.upload_image(image_bytes)
        
    order: Order = await order_service.mark_arrived(
        db, rider, order_id, photo_url=photo_url 
    )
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
@limiter.limit("5/minute")
async def raise_dispute_endpoint(
    request: Request,
    order_id: str,
    payload: OrderDisputeRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> OrderRead:
    
    result = await db.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.status in [OrderStatus.DELIVERED, OrderStatus.COMPLETED]:
        completion_time = getattr(order, "delivered_at", None) or order.updated_at
        
        if completion_time:
            if completion_time.tzinfo is None:
                completion_time = completion_time.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > completion_time + timedelta(hours=24):
                raise HTTPException(
                    status_code=400, 
                    detail="The 24-hour dispute window for this order has closed."
                )

    updated_order = await order_service.raise_dispute(
        db, current_user, order_id, reason=payload.reason
    )
    
    return OrderRead.model_validate(updated_order)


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


@router.post("/{order_id}/rate", status_code=status.HTTP_204_NO_CONTENT)
async def rate_order_endpoint(
    order_id: str,
    payload: RateOrderRequest,
    buyer: User = Depends(require_buyer),
    db: AsyncSession = Depends(get_db),
):
    await order_service.rate_rider(db, buyer, order_id, score=payload.score, comment=payload.comment)
    return None


@router.get("/{order_id}/eta")
async def get_order_eta(
    order_id: str, 
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: User = Depends(get_current_user)
):
    order = await db.get(Order, order_id)
    if not order or not order.rider_id:
        raise HTTPException(status_code=400, detail="Rider not assigned yet")

    rider = (await db.execute(select(RiderProfile).where(RiderProfile.user_id == order.rider_id))).scalars().first()
    if not rider or not rider.current_lat or not rider.current_lng:
        return {"eta_minutes": None}

    async with httpx.AsyncClient() as client:
        geo_res = await client.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": order.dropoff_address, "format": "json", "limit": 1},
            headers={"User-Agent": "DeliveryApp/1.0"}
        )
        geo_data = geo_res.json()
        if not geo_data:
            return {"eta_minutes": None}
        
        dropoff_lat = geo_data[0]["lat"]
        dropoff_lng = geo_data[0]["lon"]

        osrm_url = f"http://router.project-osrm.org/route/v1/driving/{rider.current_lng},{rider.current_lat};{dropoff_lng},{dropoff_lat}?overview=false"
        route_res = await client.get(osrm_url)
        route_data = route_res.json()

        if route_data.get("code") == "Ok" and route_data.get("routes"):
            duration_seconds = route_data["routes"][0]["duration"]
            eta_minutes = int((duration_seconds / 60) * 1.2) 
            return {"eta_minutes": eta_minutes}
    
    return {"eta_minutes": None}


# =====================================================================
# QR / PIN DELIVERY ENDPOINTS
# =====================================================================

def hash_token(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()

@router.get("/{order_id}/delivery-qr")
async def get_delivery_qr(
    order_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: User = Depends(get_current_user)
):
    order = await db.get(Order, order_id)
    if not order or order.buyer_id != current_user.id:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status != "in_transit":
        raise HTTPException(status_code=400, detail="Order is not in transit")

    pin = str(secrets.randbelow(900000) + 100000)
    
    order.delivery_token_hash = hash_token(pin)
    # Using timezone-naive UTC to match your database model
    order.delivery_token_expires = datetime.utcnow() + timedelta(hours=12)
    order.delivery_attempts = 0
    await db.commit()
    
    return {"token": pin}


@router.post("/{order_id}/confirm-delivery", response_model=OrderRead)
async def confirm_delivery_via_qr(
    order_id: str,
    payload: QRConfirmRequest, # ✅ Uses the correct schema
    rider_and_profile: Annotated[
        tuple[User, RiderProfile], Depends(get_current_rider)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderRead:
    rider, _ = rider_and_profile
    
    # ✅ This service function handles the wallet settlement, attempt limit, and hash check.
    order = await order_service.confirm_qr(
        db, rider, order_id, qr_token=payload.token
    )
    return OrderRead.model_validate(order)