# backend/app/api/users.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.user import UserRead, UserUpdate, UpdatePasswordRequest
from app.core.security import verify_password, hash_password

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserRead)
async def get_my_profile(current_user: User = Depends(get_current_user)):
    """Return the currently authenticated user's profile."""
    return current_user


@router.patch("/me", response_model=UserRead)
async def update_my_profile(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # 1. Check if new email is already taken by someone else
    if payload.email and payload.email != current_user.email:
        existing = await db.execute(select(User).where(User.email == payload.email))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Email is already in use.")
        current_user.email = payload.email

    # 2. Check if new phone is already taken by someone else
    if payload.phone and payload.phone != current_user.phone:
        existing = await db.execute(select(User).where(User.phone == payload.phone))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Phone number is already in use.")
        current_user.phone = payload.phone

    # 3. Update basic profile fields
    if payload.full_name:
        current_user.full_name = payload.full_name
    if payload.bvn:
        current_user.bvn = payload.bvn
    if payload.nin:
        current_user.nin = payload.nin

    # 4. Update Bank Details
    if payload.account_number:
        if not payload.account_number.isdigit() or len(payload.account_number) != 10:
            raise HTTPException(status_code=400, detail="Account number must be exactly 10 digits.")
        current_user.account_number = payload.account_number

    if payload.bank_name:
        current_user.bank_name = payload.bank_name

    if payload.account_name:
        # 🚨 Enforce the Name Match requirement
        # We compare against current_user.full_name (which might have just been updated above)
        # We also remove extra spaces and ignore case for safety.
        clean_account_name = payload.account_name.strip().replace(" ", "").lower()
        clean_full_name = current_user.full_name.strip().replace(" ", "").lower()
        
        if clean_account_name != clean_full_name:
            raise HTTPException(
                status_code=400, 
                detail=f"Account name ({payload.account_name}) must match your full name ({current_user.full_name})."
            )
        current_user.account_name = payload.account_name

    # 5. Save to database
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.patch("/me/password")
async def update_my_password(
    data: UpdatePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update the user's password."""
    if not verify_password(data.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Incorrect current password")

    current_user.password_hash = hash_password(data.new_password)
    await db.commit()
    return {"message": "Password updated successfully"}