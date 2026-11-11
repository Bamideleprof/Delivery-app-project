"""
Authentication routes — signup, login, and current-user lookup.
All routes are mounted under `/{API_VERSION}/auth`.
"""
import random
import logging
from fastapi import APIRouter, Depends, status, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import select
from datetime import datetime, timedelta
from enum import Enum

from app.api.deps import get_current_user, get_db
from app.core.security import create_access_token, hash_password
from app.services import notification_service
from app.models.user import User, UserRole
from app.models.wallet import Wallet
from app.schemas.auth import LoginRequest, SignupRequest, TokenResponse, ForgotPasswordRequest, ResetPasswordRequest
from app.schemas.user import UserRead
from app.schemas.wallet import WalletRead
from app.services.auth_service import (
    authenticate,
    get_wallet_for_user,
    signup as signup_service,
)

logger = logging.getLogger(__name__)
limiter = Limiter(key_func=get_remote_address)

router: APIRouter = APIRouter(prefix="/auth", tags=["auth"])


def _build_token_response(user: User, wallet: Wallet) -> TokenResponse:
    """
    Construct the standard auth response (token + user + wallet).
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


class UserRoleProtocol(Enum):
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
        identifier=payload.identifier,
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


@router.post("/forgot-password")
@limiter.limit("3/minute")
async def forgot_password(request: Request, payload: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    # ✅ Fixed: Using payload.email instead of payload.identifier
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()
    
    if user:
        otp = str(random.randint(100000, 999999))
        user.reset_otp = otp
        user.reset_otp_expires_at = datetime.utcnow() + timedelta(minutes=10)
        await db.commit()
        
        # 🚀 DEV MODE: Print to terminal for fast testing
        # logger.info(f"\n🔑 [DEV MODE] Password reset OTP for {payload.email} is: {otp}\n")
        
        # ✅ Only send Email
        await notification_service.send_email_otp(user.email, otp)
    
    return {"message": "If an account exists, an OTP has been sent."}


@router.post("/reset-password")
@limiter.limit("5/minute")
async def reset_password(request: Request, payload: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    # ✅ Fixed: Using payload.email instead of payload.identifier
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()
    
    if not user or user.reset_otp != payload.otp or user.reset_otp_expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    
    user.password_hash = hash_password(payload.new_password)
    user.reset_otp = None
    user.reset_otp_expires_at = None
    await db.commit()
    return {"message": "Password updated successfully."}