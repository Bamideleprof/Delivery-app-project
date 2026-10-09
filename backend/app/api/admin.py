"""
Admin routes.

Prefix: /{API_VERSION}/admin

All routes require role=admin.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.database import get_db
from app.models.rider_profile import RiderProfile
from app.models.user import User
from app.schemas.rider import RiderProfileRead, RiderRejectRequest
from app.services import rider_service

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