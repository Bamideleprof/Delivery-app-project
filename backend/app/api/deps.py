"""
Shared FastAPI dependencies.

Provides:
    - Authentication: get_current_user (any authenticated user)
    - Role guards: require_buyer, require_rider, require_admin
    - Rider helpers: get_current_rider (approved only),
                     get_current_rider_any_status (any status, for /apply and /me)
"""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError  # type: ignore[import-untyped]
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import decode_token
from app.database import get_db
from app.models.rider_profile import ApprovalStatus, RiderProfile
from app.models.user import User, UserRole
from app.services import rider_service
from app.services.auth_service import get_user_by_id

# `auto_error=False` lets us raise our own AuthenticationError
# so every error response has the same JSON shape.
bearer_scheme: HTTPBearer = HTTPBearer(auto_error=False)


# ---------- Authentication ----------

async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """
    Resolve the authenticated user from a Bearer token.

    Args:
        credentials: Parsed Authorization header (or None if absent).
        db: Active database session.

    Returns:
        The authenticated `User`.

    Raises:
        AuthenticationError: If the token is missing, malformed, expired,
            or belongs to an inactive/nonexistent user.
    """
    if credentials is None:
        raise AuthenticationError("Not authenticated.")

    try:
        payload: dict[str, object] = decode_token(credentials.credentials)
    except ExpiredSignatureError:
        raise AuthenticationError("Token has expired.")
    except InvalidTokenError:
        raise AuthenticationError("Invalid token.")

    user_id: object = payload.get("sub")
    if not isinstance(user_id, str) or not user_id:
        raise AuthenticationError("Invalid token payload.")

    user: User | None = await get_user_by_id(db, user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("User not found or inactive.")

    return user


# ---------- Role guards ----------

def require_role(*allowed_roles: UserRole):
    """
    Build a dependency that requires the current user to hold one of the
    given roles.

    Usage:
        @router.get("/rider-only")
        async def route(user: User = Depends(require_rider)): ...
    """

    async def role_checker(
        user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if user.role not in allowed_roles:
            raise AuthorizationError("Insufficient permissions for this action.")
        return user

    return role_checker


require_buyer = require_role(UserRole.BUYER)
require_rider = require_role(UserRole.RIDER)
require_admin = require_role(UserRole.ADMIN)


# ---------- Rider dependencies ----------

async def get_current_rider_any_status(
    user: Annotated[User, Depends(require_rider)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> tuple[User, RiderProfile]:
    """
    Return (user, rider_profile) without enforcing approval status.

    Use for routes where a pending/rejected rider still needs access —
    specifically /riders/apply and /riders/me.

    Raises:
        RiderProfileNotFoundError: If no profile exists yet.
    """
    profile: RiderProfile = await rider_service.get_rider_profile(db, user.id)
    return user, profile


async def get_current_rider(
    user: Annotated[User, Depends(require_rider)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> tuple[User, RiderProfile]:
    """
    Return (user, rider_profile) and enforce approval.

    Use for rider-only routes that require an active, approved rider
    (e.g., going online, updating location, accepting orders).

    Raises:
        RiderProfileNotFoundError: If no profile exists yet.
        RiderNotApprovedError: If approval_status != approved.
    """
    profile: RiderProfile = await rider_service.get_rider_profile(db, user.id)
    if profile.approval_status != ApprovalStatus.APPROVED:
        raise rider_service.RiderNotApprovedError(status=profile.approval_status)
    return user, profile