"""
Authentication routes — signup, login, and current-user lookup.

All routes are mounted under `/{API_VERSION}/auth`.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.security import create_access_token
from app.database import get_db
from app.models.user import User, UserRole
from app.models.wallet import Wallet
from app.schemas.auth import LoginRequest, SignupRequest, TokenResponse
from app.schemas.user import UserRead
from app.schemas.wallet import WalletRead
from app.services.auth_service import (
    authenticate,
    get_wallet_for_user,
    signup as signup_service,
)

router: APIRouter = APIRouter(prefix="/auth", tags=["auth"])


def _build_token_response(user: User, wallet: Wallet) -> TokenResponse:
    """
    Construct the standard auth response (token + user + wallet).

    Args:
        user: The authenticated user.
        wallet: The user's wallet.

    Returns:
        A populated `TokenResponse`.
    """
    role_value: str = (
        user.role.value 
        if isinstance(user.role, UserRole) 
        else str(user.role)
    )
    access_token: str = create_access_token(
        subject=user.id,
        extra_claims={"role": role_value},
    )
    return TokenResponse(
        access_token=access_token,
        user=UserRead.model_validate(user),
        wallet=WalletRead.model_validate(wallet),
    )


# `UserRole` is an Enum; we just need its `.value`. Defined here to keep
# the helper above free of an extra import.
from enum import Enum  # noqa: E402


class UserRoleProtocol(Enum):  # type: ignore[misc]
    """Sentinel used only for the isinstance check above."""


@router.post(
    "/signup",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new buyer or rider.",
)
async def signup_endpoint(
    payload: SignupRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    user, wallet = await signup_service(
        db,
        phone=payload.phone,
        full_name=payload.full_name,
        password=payload.password,
        role=payload.role,
        email=payload.email,
    )
    return _build_token_response(user, wallet)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate with phone and password.",
)
async def login_endpoint(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    user: User = await authenticate(
        db,
        phone=payload.phone,
        password=payload.password,
    )
    wallet: Wallet = await get_wallet_for_user(db, user.id)
    return _build_token_response(user, wallet)


@router.get(
    "/me",
    response_model=UserRead,
    summary="Return the currently authenticated user.",
)
async def me_endpoint(
    current_user: User = Depends(get_current_user),
) -> UserRead:
    return UserRead.model_validate(current_user)