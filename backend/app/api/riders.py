"""
Rider-facing routes.

Prefix: /{API_VERSION}/riders

Authorization:
    - /apply         requires role=rider (no profile yet)
    - /me            requires role=rider (profile may be any status)
    - /online        requires approved rider (via service check)
    - /location      requires approved rider
    - /bank-details  requires approved rider
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_current_rider,
    get_current_rider_any_status,
    require_rider,
)
from app.database import get_db
from app.models.rider_profile import RiderProfile
from app.models.user import User
from app.schemas.rider import (
    BankVerifyRequest,
    LocationUpdateRequest,
    RiderApplyRequest,
    RiderProfileRead,
)
from app.services import rider_service, bank_service

router: APIRouter = APIRouter(prefix="/riders", tags=["riders"])


@router.post(
    "/apply",
    response_model=RiderProfileRead,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a rider application.",
    description=(
        "Requires an authenticated user with role='rider' who has not "
        "yet applied. Returns the created profile in 'pending' state."
    ),
)
async def apply_endpoint(
    payload: RiderApplyRequest,
    current_user: User = Depends(require_rider),
    db: AsyncSession = Depends(get_db),
) -> RiderProfileRead:
    profile: RiderProfile = await rider_service.apply(
        db,
        current_user,
        id_type=payload.id_type,
        id_number=payload.id_number,
        id_photo_url=payload.id_photo_url,
        selfie_url=payload.selfie_url,
        has_drivers_license=payload.has_drivers_license,
        license_photo_url=payload.license_photo_url,
        bike_plate_number=payload.bike_plate_number,
        bike_photo_url=payload.bike_photo_url,
        bike_make_model=payload.bike_make_model,
    )
    return RiderProfileRead.model_validate(profile)


@router.get(
    "/me",
    response_model=RiderProfileRead,
    summary="Get the current rider's profile.",
)
async def me_endpoint(
    user_and_profile: tuple[User, RiderProfile] = Depends(get_current_rider_any_status),
) -> RiderProfileRead:
    _, profile = user_and_profile
    return RiderProfileRead.model_validate(profile)


@router.patch(
    "/online",
    response_model=RiderProfileRead,
    summary="Toggle rider online status.",
    description=(
        "Set is_online to true or false. Going offline also forces "
        "is_available to false. Requires an approved rider."
    ),
)
async def set_online_endpoint(
    is_online: bool,
    user_and_profile: tuple[User, RiderProfile] = Depends(get_current_rider_any_status),
    db: AsyncSession = Depends(get_db),
) -> RiderProfileRead:
    user, _ = user_and_profile
    profile: RiderProfile = await rider_service.set_online(
        db, user, is_online=is_online
    )
    return RiderProfileRead.model_validate(profile)


@router.patch(
    "/location",
    response_model=RiderProfileRead,
    summary="Update rider live location.",
    description=(
        "Called periodically while the rider is online. Cheap, "
        "high-frequency — no audit row is written."
    ),
)
async def update_location_endpoint(
    payload: LocationUpdateRequest,
    user_and_profile: tuple[User, RiderProfile] = Depends(get_current_rider_any_status),
    db: AsyncSession = Depends(get_db),
) -> RiderProfileRead:
    user, _ = user_and_profile
    profile: RiderProfile = await rider_service.update_location(
        db, user, lat=payload.lat, lng=payload.lng
    )
    return RiderProfileRead.model_validate(profile)


@router.post(
    "/bank-details/verify",
    response_model=RiderProfileRead,
    summary="Verify and save bank details for withdrawals.",
    description=(
        "Resolves the account holder's name via Monnify (or dry-run), "
        "then saves the details to the rider's profile. Required before "
        "the rider's first withdrawal."
    ),
)
async def verify_and_save_bank_details_endpoint(
    payload: BankVerifyRequest,
    user_and_profile: tuple[User, RiderProfile] = Depends(get_current_rider),
    db: AsyncSession = Depends(get_db),
) -> RiderProfileRead:
    user, _ = user_and_profile

    # Resolve the account name first.
    verified_name: str = await bank_service.verify_account_name(
        bank_code=payload.bank_code,
        account_number=payload.bank_account_number,
    )

    # Save only after successful verification.
    profile: RiderProfile = await rider_service.set_bank_details(
        db,
        user,
        bank_code=payload.bank_code,
        bank_account_number=payload.bank_account_number,
        bank_account_name=verified_name,
    )
    return RiderProfileRead.model_validate(profile)