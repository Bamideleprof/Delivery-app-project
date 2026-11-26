"""
Rider business logic — application, approval, availability, location.

Coordinates RiderProfile lifecycle. Raises AppError subclasses that the
global handler translates into HTTP responses.
"""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import (
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)
from app.models.rider_profile import ApprovalStatus, IDType, RiderProfile
from app.models.user import User, UserRole


# ---------- Domain errors ----------

class UserNotRiderError(AuthorizationError):
    """Raised when a non-rider tries to access rider-only functionality."""

    code: str = "user_not_rider"

    def __init__(self, user_id: str) -> None:
        super().__init__(
            message="This action requires a rider account.",
            context={"user_id": user_id},
        )


class RiderProfileNotFoundError(NotFoundError):
    """Raised when a rider has no profile row yet."""

    code: str = "rider_profile_not_found"

    def __init__(self, user_id: str) -> None:
        super().__init__(
            message="Rider profile not found. Apply first.",
            context={"user_id": user_id},
        )


class RiderApplicationExistsError(ConflictError):
    """Raised when a rider tries to submit a second application."""

    code: str = "rider_application_exists"

    def __init__(self, user_id: str) -> None:
        super().__init__(
            message="A rider application already exists for this account.",
            context={"user_id": user_id},
        )


class RiderNotApprovedError(AuthorizationError):
    """Raised when a pending/rejected/suspended rider tries an action."""

    code: str = "rider_not_approved"

    def __init__(self, status: ApprovalStatus) -> None:
        super().__init__(
            message="Your rider account is not approved.",
            context={"approval_status": status.value},
        )


class InvalidStatusTransitionError(ValidationError):
    """Raised when an approval action is invalid for the current state."""

    code: str = "invalid_status_transition"


class BankDetailsIncompleteError(ValidationError):
    """Raised when trying to use bank features before details are verified."""

    code: str = "bank_details_incomplete"

    def __init__(self) -> None:
        super().__init__(
            message="Bank details must be added and verified before this action."
        )


# ---------- Lookups ----------

async def get_rider_profile(
    db: AsyncSession,
    user_id: str,
) -> RiderProfile:
    """
    Load a rider profile by user id, or raise.

    Args:
        db: Active async session.
        user_id: The owning user's UUID.

    Returns:
        The `RiderProfile` instance.

    Raises:
        RiderProfileNotFoundError: If no profile exists for this user.
    """
    statement = select(RiderProfile).where(RiderProfile.user_id == user_id)
    result = await db.execute(statement)
    profile: RiderProfile | None = result.scalar_one_or_none()
    if profile is None:
        raise RiderProfileNotFoundError(user_id=user_id)
    return profile


async def get_profile_by_id(
    db: AsyncSession,
    profile_id: str,
) -> RiderProfile:
    """Load a rider profile by its own id."""
    statement = select(RiderProfile).where(RiderProfile.id == profile_id)
    result = await db.execute(statement)
    profile: RiderProfile | None = result.scalar_one_or_none()
    if profile is None:
        raise NotFoundError(
            message="Rider profile not found.",
            context={"profile_id": profile_id},
        )
    return profile


async def list_pending_profiles(db: AsyncSession) -> list[RiderProfile]:
    """Return all rider applications with status=pending, oldest first."""
    statement = (
        select(RiderProfile)
        .options(selectinload(RiderProfile.user))
        .where(RiderProfile.approval_status == ApprovalStatus.PENDING)
        .order_by(RiderProfile.created_at.asc())
    )
    result = await db.execute(statement)
    return list(result.scalars().all())


# ---------- Application ----------

async def apply(
    db: AsyncSession,
    user: User,
    *,
    id_type: IDType,
    id_number: str,
    id_photo_url: str,
    selfie_url: str,
    has_drivers_license: bool,
    license_photo_url: str | None,
    bike_plate_number: str,
    bike_photo_url: str,
    bike_make_model: str | None,
) -> RiderProfile:
    """
    Create a rider application for a user with role='rider'.

    Args:
        db: Active async session.
        user: The authenticated user (must have role=rider).
        (other args) Document and vehicle data from the request.

    Returns:
        The newly created `RiderProfile` in `pending` state.

    Raises:
        UserNotRiderError: If the user's role is not 'rider'.
        RiderApplicationExistsError: If a profile already exists.
    """
    if user.role != UserRole.RIDER:
        raise UserNotRiderError(user_id=user.id)

    existing_statement = select(RiderProfile).where(RiderProfile.user_id == user.id)
    existing_result = await db.execute(existing_statement)
    if existing_result.scalar_one_or_none() is not None:
        raise RiderApplicationExistsError(user_id=user.id)

    profile: RiderProfile = RiderProfile(
        user_id=user.id,
        id_type=id_type,
        id_number=id_number,
        id_photo_url=id_photo_url,
        selfie_url=selfie_url,
        has_drivers_license=has_drivers_license,
        license_photo_url=license_photo_url,
        bike_plate_number=bike_plate_number,
        bike_photo_url=bike_photo_url,
        bike_make_model=bike_make_model,
        approval_status=ApprovalStatus.PENDING,
    )
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return profile


# ---------- Availability ----------

async def set_online(
    db: AsyncSession,
    user: User,
    *,
    is_online: bool,
) -> RiderProfile:
    """
    Toggle a rider online/offline.

    When going offline, `is_available` is also forced to False — a rider
    who is offline cannot receive orders.

    Raises:
        RiderNotApprovedError: If approval_status != approved.
    """
    profile: RiderProfile = await get_rider_profile(db, user.id)
    if profile.approval_status != ApprovalStatus.APPROVED:
        raise RiderNotApprovedError(status=profile.approval_status)

    profile.is_online = is_online
    if not is_online:
        profile.is_available = False

    await db.commit()
    await db.refresh(profile)
    return profile


async def update_location(
    db: AsyncSession,
    user: User,
    *,
    lat: Decimal,
    lng: Decimal,
) -> RiderProfile:
    """
    Update a rider's current location and last_location_at.

    Location updates are cheap and frequent — no audit row is created.
    """
    profile: RiderProfile = await get_rider_profile(db, user.id)
    profile.current_lat = lat
    profile.current_lng = lng
    profile.last_location_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(profile)
    return profile


# ---------- Bank details ----------

async def set_bank_details(
    db: AsyncSession,
    user: User,
    *,
    bank_code: str,
    bank_account_number: str,
    bank_account_name: str,
) -> RiderProfile:
    """
    Save verified bank details on a rider's profile.

    Assumes the account name was verified via Monnify before this call.
    A rider must add bank details before their first withdrawal.
    """
    profile: RiderProfile = await get_rider_profile(db, user.id)
    profile.bank_code = bank_code
    profile.bank_account_number = bank_account_number
    profile.bank_account_name = bank_account_name
    profile.bank_verified_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(profile)
    return profile


async def ensure_bank_details_ready(
    db: AsyncSession,
    user: User,
) -> RiderProfile:
    """
    Return the rider's profile, or raise if bank details are missing.

    Used by the withdrawal flow before initiating a transfer.
    """
    profile: RiderProfile = await get_rider_profile(db, user.id)
    if (
        profile.bank_code is None
        or profile.bank_account_number is None
        or profile.bank_account_name is None
        or profile.bank_verified_at is None
    ):
        raise BankDetailsIncompleteError()
    return profile


# ---------- Admin actions ----------

async def approve_application(
    db: AsyncSession,
    profile_id: str,
) -> RiderProfile:
    """Mark a pending application as approved."""
    profile: RiderProfile = await get_profile_by_id(db, profile_id)
    if profile.approval_status != ApprovalStatus.PENDING:
        raise InvalidStatusTransitionError(
            message="Only pending applications can be approved.",
            context={"current_status": profile.approval_status.value},
        )
    now: datetime = datetime.now(timezone.utc)
    profile.approval_status = ApprovalStatus.APPROVED
    profile.approved_at = now
    profile.rejection_reason = None
    profile.rejected_at = None
    await db.commit()
    await db.refresh(profile)
    return profile


async def reject_application(
    db: AsyncSession,
    profile_id: str,
    *,
    reason: str,
) -> RiderProfile:
    """Mark a pending application as rejected with a required reason."""
    profile: RiderProfile = await get_profile_by_id(db, profile_id)
    if profile.approval_status != ApprovalStatus.PENDING:
        raise InvalidStatusTransitionError(
            message="Only pending applications can be rejected.",
            context={"current_status": profile.approval_status.value},
        )
    now: datetime = datetime.now(timezone.utc)
    profile.approval_status = ApprovalStatus.REJECTED
    profile.rejection_reason = reason
    profile.rejected_at = now
    profile.is_online = False
    profile.is_available = False
    await db.commit()
    await db.refresh(profile)
    return profile