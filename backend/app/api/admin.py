"""
Admin routes.

Prefix: /{API_VERSION}/admin

All routes require role=admin.
"""
from datetime import datetime, timezone, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, status, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select, or_
from sqlalchemy.orm import selectinload

from app.models.order import Order, OrderStatus
from app.api.deps import require_admin
from app.database import get_db
from app.models.rider_profile import RiderProfile
from app.models.user import User, UserRole
from app.schemas.rider import RiderProfileRead, RiderRejectRequest
from app.services import rider_service, admin_service
from app.schemas.admin_dashboard import AdminAnalyticsResponse, AdminUserResponse
from app.models.message import Message
from app.schemas.user import UserRead

from app.schemas.admin import (
    AdminOrderDetail,
    AdminOrderListItem,
    AdminOrderListResponse,
    ResolveDisputeRequest,
)

router: APIRouter = APIRouter(prefix="/admin", tags=["admin"])


@router.get(
    "/riders/pending",
    response_model=list[RiderProfileRead],
    summary="List all pending rider applications.",
    description="Returns applications oldest-first, for admin review.",
)
async def list_pending_riders_endpoint(
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> list[RiderProfileRead]:
    profiles: list[RiderProfile] = await rider_service.list_pending_profiles(db)
    return [RiderProfileRead.model_validate(p) for p in profiles]


@router.post(
    "/riders/{profile_id}/approve",
    response_model=RiderProfileRead,
    summary="Approve a pending rider application.",
)
async def approve_rider_endpoint(
    profile_id: str,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> RiderProfileRead:
    profile: RiderProfile = await rider_service.approve_application(
        db, profile_id
    )
    return RiderProfileRead.model_validate(profile)


@router.post(
    "/riders/{profile_id}/reject",
    response_model=RiderProfileRead,
    status_code=status.HTTP_200_OK,
    summary="Reject a pending rider application.",
    description="Requires a rejection reason (5–500 characters).",
)
async def reject_rider_endpoint(
    profile_id: str,
    payload: RiderRejectRequest,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> RiderProfileRead:
    profile: RiderProfile = await rider_service.reject_application(
        db, profile_id, reason=payload.reason
    )
    return RiderProfileRead.model_validate(profile)

# =====================================================================
# Orders
# =====================================================================

@router.get(
    "/orders",
    response_model=AdminOrderListResponse,
    summary="List orders with optional filters.",
    description=(
        "Returns all orders, newest first. Filters are optional. "
        "Pagination via limit/offset."
    ),
)
async def admin_list_orders_endpoint(
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    status: Annotated[OrderStatus | None, Query()] = None,
    buyer_id: Annotated[str | None, Query()] = None,
    rider_id: Annotated[str | None, Query()] = None,
    dispute_flagged: Annotated[bool | None, Query()] = None,
    created_from: Annotated[datetime | None, Query()] = None,
    created_to: Annotated[datetime | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AdminOrderListResponse:
    orders, total = await admin_service.list_orders(
        db,
        status=status,
        buyer_id=buyer_id,
        rider_id=rider_id,
        dispute_flagged=dispute_flagged,
        created_from=created_from,
        created_to=created_to,
        limit=limit,
        offset=offset,
    )
    items: list[AdminOrderListItem] = [
        AdminOrderListItem(
            id=o.id,
            order_code=o.order_code,
            status=o.status,
            buyer_id=o.buyer_id,
            rider_id=o.rider_id,
            proposed_price=str(o.proposed_price),
            agreed_price=str(o.agreed_price) if o.agreed_price is not None else None,
            platform_fee=str(o.platform_fee) if o.platform_fee is not None else None,
            rider_payout=str(o.rider_payout) if o.rider_payout is not None else None,
            dispute_flagged=o.dispute_flagged,
            dispute_reason=o.dispute_reason,
            dispute_resolved_at=o.dispute_resolved_at,
            dispute_resolution_notes=o.dispute_resolution_notes,
            created_at=o.created_at,
            updated_at=o.updated_at,
        )
        for o in orders
    ]
    return AdminOrderListResponse(
        items=items, total=total, limit=limit, offset=offset
    )


@router.get(
    "/orders/{order_id}",
    response_model=AdminOrderDetail,
    summary="Full details for a single order.",
)
async def admin_get_order_endpoint(
    order_id: str,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> AdminOrderDetail:
    o: Order = await admin_service.get_order(db, order_id)
    return AdminOrderDetail(
        id=o.id,
        order_code=o.order_code,
        status=o.status,
        buyer_id=o.buyer_id,
        rider_id=o.rider_id,
        pickup_address=o.pickup_address,
        pickup_lat=str(o.pickup_lat) if o.pickup_lat is not None else None,
        pickup_lng=str(o.pickup_lng) if o.pickup_lng is not None else None,
        pickup_contact_name=o.pickup_contact_name,
        pickup_contact_phone=o.pickup_contact_phone,
        dropoff_address=o.dropoff_address,
        dropoff_lat=str(o.dropoff_lat) if o.dropoff_lat is not None else None,
        dropoff_lng=str(o.dropoff_lng) if o.dropoff_lng is not None else None,
        recipient_name=o.recipient_name,
        recipient_phone=o.recipient_phone,
        item_description=o.item_description,
        item_size=o.item_size.value if hasattr(o.item_size, "value") else str(o.item_size),
        item_photo_url=o.item_photo_url,
        special_notes=o.special_notes,
        proposed_price=str(o.proposed_price),
        agreed_price=str(o.agreed_price) if o.agreed_price is not None else None,
        platform_fee=str(o.platform_fee) if o.platform_fee is not None else None,
        rider_payout=str(o.rider_payout) if o.rider_payout is not None else None,
        cancellation_reason=o.cancellation_reason,
        cancelled_by=o.cancelled_by,
        confirmation_method=(
            o.confirmation_method.value
            if hasattr(o.confirmation_method, "value")
            else str(o.confirmation_method)
        ),
        auto_confirmed=o.auto_confirmed,
        dispute_flagged=o.dispute_flagged,
        dispute_reason=o.dispute_reason,
        dispute_raised_at=o.dispute_raised_at,
        dispute_resolved_at=o.dispute_resolved_at,
        dispute_resolution_notes=o.dispute_resolution_notes,
        created_at=o.created_at,
        updated_at=o.updated_at,
        accepted_at=o.accepted_at,
        paid_at=o.paid_at,
        picked_up_at=o.picked_up_at,
        in_transit_at=o.in_transit_at,
        delivered_at=o.delivered_at,
        completed_at=o.completed_at,
        cancelled_at=o.cancelled_at,
    )


# =====================================================================
# Disputes
# =====================================================================

@router.get(
    "/disputes",
    response_model=AdminOrderListResponse,
    summary="List disputed orders (open by default).",
    description=(
        "Returns orders flagged as disputed. Pass include_resolved=true "
        "to also see disputes that have already been resolved."
    ),
)
async def admin_list_disputes_endpoint(
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    include_resolved: Annotated[bool, Query()] = True,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AdminOrderListResponse:
    orders, total = await admin_service.list_disputes(
        db,
        include_resolved=include_resolved,
        limit=limit,
        offset=offset,
    )
    items: list[AdminOrderListItem] = [
        AdminOrderListItem(
            id=o.id,
            order_code=o.order_code,
            status=o.status,
            buyer_id=o.buyer_id,
            rider_id=o.rider_id,
            proposed_price=str(o.proposed_price),
            agreed_price=str(o.agreed_price) if o.agreed_price is not None else None,
            platform_fee=str(o.platform_fee) if o.platform_fee is not None else None,
            rider_payout=str(o.rider_payout) if o.rider_payout is not None else None,
            dispute_flagged=o.dispute_flagged,
            dispute_reason=o.dispute_reason,
            dispute_resolved_at=o.dispute_resolved_at,
            dispute_resolution_notes=o.dispute_resolution_notes,
            created_at=o.created_at,
            updated_at=o.updated_at,
        )
        for o in orders
    ]
    return AdminOrderListResponse(
        items=items, total=total, limit=limit, offset=offset
    )


@router.post("/orders/{order_id}/resolve")
async def admin_resolve_dispute_endpoint(
    order_id: str,
    payload: ResolveDisputeRequest,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    order = await admin_service.resolve_dispute(
        db, 
        order_id=order_id, 
        action=payload.action, 
        resolution_notes=payload.resolution_notes
    )
    return await admin_get_order_endpoint(order_id=order.id, _admin=_admin, db=db)


@router.get("/analytics", response_model=AdminAnalyticsResponse)
async def get_analytics(
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    # 1. Total Revenue (Sum of platform fees for delivered/completed orders)
    rev_stmt = select(func.sum(Order.platform_fee)).where(
        Order.status.in_([OrderStatus.DELIVERED, OrderStatus.COMPLETED])
    )
    total_revenue = (await db.execute(rev_stmt)).scalar() or 0.0

    # 2. Trips Today
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    trips_stmt = select(func.count()).select_from(Order).where(Order.created_at >= today)
    trips_today = (await db.execute(trips_stmt)).scalar() or 0

    # 3. Total Users
    users_stmt = select(func.count()).select_from(User)
    total_users = (await db.execute(users_stmt)).scalar() or 0

    # 4. Online Riders
    riders_stmt = select(func.count()).select_from(RiderProfile).where(RiderProfile.is_online == True)
    online_riders = (await db.execute(riders_stmt)).scalar() or 0

    return AdminAnalyticsResponse(
        total_revenue=float(total_revenue),
        trips_today=trips_today,
        total_users=total_users,
        online_riders=online_riders
    )

@router.get("/users", response_model=list[AdminUserResponse])
async def get_all_users(
    search: str = "",
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(User).order_by(User.created_at.desc()).limit(100)
    if search:
        stmt = stmt.where(
            or_(
                User.phone.ilike(f"%{search}%"),
                User.full_name.ilike(f"%{search}%")
            )
        )
    result = await db.execute(stmt)
    users = result.scalars().all()

    return [
        AdminUserResponse(
            id=u.id, full_name=u.full_name, phone=u.phone or "",
            role=u.role.value, is_active=u.is_active, created_at=u.created_at.isoformat()
        ) for u in users
    ]

@router.patch("/users/{user_id}/toggle-ban")
async def toggle_user_ban(
    user_id: str,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")
    if user.role == UserRole.ADMIN:
        raise HTTPException(400, "Cannot ban an admin")

    user.is_active = not user.is_active
    await db.commit()
    return {"status": "success", "is_active": user.is_active}


@router.get("/orders/{order_id}/messages")
async def admin_get_order_messages(
    order_id: str,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """
    Fetch the chat history between the Customer and Rider for a specific order.
    """
    
    stmt = (
        select(Message)
        .where(Message.order_id == order_id)
        .order_by(Message.created_at.asc())
    )
    result = await db.execute(stmt)
    messages = result.scalars().all()
    
    return [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "message_type": m.message_type.value if hasattr(m.message_type, 'value') else str(m.message_type),
            "content": m.content,
            "attachment_url": m.attachment_url,
            "created_at": m.created_at.isoformat()
        } for m in messages
    ]
    
@router.get("/riders/online")
async def get_online_riders(
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Fetch all online riders with their current GPS location."""
    from app.models.rider_profile import RiderProfile
    
    stmt = (
        select(RiderProfile)
        .options(selectinload(RiderProfile.user))
        .where(RiderProfile.is_online == True)
        .where(RiderProfile.current_lat.is_not(None))
    )
    result = await db.execute(stmt)
    riders = result.scalars().all()
    
    return [
        {
            "id": r.id,
            "name": r.user.full_name,
            "lat": float(r.current_lat),
            "lng": float(r.current_lng),
            "bike": r.bike_plate_number
        } for r in riders
    ]
    
@router.post("/orders/{order_id}/assign/{rider_id}")
async def assign_rider_to_order(
    order_id: str, rider_id: str, 
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin)
):
    order = await db.get(Order, order_id)
    if not order or order.status not in ['requested', 'paid']:
        raise HTTPException(400, "Order cannot be assigned.")
    
    order.rider_id = rider_id
    order.status = 'paid' # Or 'accepted' depending on your flow
    await db.commit()
    return {"message": "Rider assigned successfully"}


@router.get("/riders/{user_id}/profile", response_model=RiderProfileRead)
async def get_rider_profile_by_user_id(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
   
    # ✅ ADD .options(selectinload(RiderProfile.user))
    result = await db.execute(select(RiderProfile).options(selectinload(RiderProfile.user)).where(RiderProfile.user_id == user_id))
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Rider profile not found")
        
    return RiderProfileRead.model_validate(profile)


@router.get("/users/{user_id}", response_model=UserRead)
async def get_user_details(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Fetch full details for a specific user (Customer, Rider, or Admin)."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return UserRead.model_validate(user)