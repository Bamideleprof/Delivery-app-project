"""
Authentication business logic — signup, login, and user lookups.
"""
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
)
from app.core.security import hash_password, verify_password
from app.models.user import User, UserRole
from app.models.wallet import Wallet


# ---------- Domain errors ----------

class PhoneAlreadyRegisteredError(ConflictError):
    """Raised when a signup attempts to reuse an existing phone number."""
    code: str = "phone_already_registered"
    def __init__(self, phone: str) -> None:
        super().__init__(
            message="That phone number is already registered.",
            context={"phone": phone},
        )

class EmailAlreadyRegisteredError(ConflictError):
    """Raised when a signup attempts to reuse an existing email."""
    code: str = "email_already_registered"
    def __init__(self, email: str) -> None:
        super().__init__(
            message="That email address is already registered.",
            context={"email": email},
        )

class InvalidCredentialsError(AuthenticationError):
    """Raised when a login attempt fails on phone, email, or password."""
    code: str = "invalid_credentials"
    def __init__(self) -> None:
        super().__init__(message="Invalid email, phone number, or password.")

class InactiveAccountError(AuthorizationError):
    """Raised when a disabled account attempts to authenticate."""
    code: str = "inactive_account"
    def __init__(self) -> None:
        super().__init__(message="This account is inactive.")

class WalletNotFoundError(NotFoundError):
    """Raised when a user exists but has no wallet row (data corruption)."""
    code: str = "wallet_not_found"
    def __init__(self, user_id: str) -> None:
        super().__init__(
            message="Wallet not found for user.",
            context={"user_id": user_id},
        )


# ---------- Lookups ----------

async def get_user_by_phone(db: AsyncSession, phone: str) -> User | None:
    statement = select(User).where(User.phone == phone)
    result = await db.execute(statement)
    return result.scalar_one_or_none()

async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    statement = select(User).where(User.email == email)
    result = await db.execute(statement)
    return result.scalar_one_or_none()

async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    statement = select(User).where(User.id == user_id)
    result = await db.execute(statement)
    return result.scalar_one_or_none()

async def get_wallet_for_user(db: AsyncSession, user_id: str) -> Wallet:
    statement = select(Wallet).where(Wallet.user_id == user_id)
    result = await db.execute(statement)
    wallet: Wallet | None = result.scalar_one_or_none()
    if wallet is None:
        raise WalletNotFoundError(user_id=user_id)
    return wallet


# ---------- Signup / Login ----------

async def signup(
    db: AsyncSession,
    *,
    phone: str | None = None,  # ✅ Fixed syntax error here (removed stray comma)
    full_name: str,
    password: str,
    role: str,
    email: str | None = None,
) -> tuple[User, Wallet]:
    
    # 1. Check if phone exists (only if provided)
    if phone:
        existing_user: User | None = await get_user_by_phone(db, phone)
        if existing_user is not None:
            raise PhoneAlreadyRegisteredError(phone=phone)

    # 2. Check if email exists (only if provided)
    if email:
        existing_email_user: User | None = await get_user_by_email(db, email)
        if existing_email_user is not None:
            raise EmailAlreadyRegisteredError(email=email)

    # 3. Create the user
    user: User = User(
        phone=phone, # Can be None now
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role=UserRole(role),
    )
    db.add(user)
    await db.flush()  # assigns user.id

    # 4. Create the wallet
    wallet: Wallet = Wallet(user_id=user.id)
    db.add(wallet)
    await db.flush()

    await db.commit()
    await db.refresh(user)
    await db.refresh(wallet)
    return user, wallet


async def authenticate(db: AsyncSession, identifier: str, password: str) -> User:
    # 1. Normalize phone number (handles 080..., +234..., 234...)
    normalized_phone = identifier.strip().replace(" ", "").replace("-", "")
    if normalized_phone.startswith("+"):
        normalized_phone = normalized_phone[1:]
    if normalized_phone.startswith("0"):
        normalized_phone = "234" + normalized_phone[1:]

    # 2. Check if the identifier matches the email OR the phone
    result = await db.execute(
        select(User).where(
            or_(
                User.email == identifier,
                User.phone == identifier,
                User.phone == normalized_phone
            )
        )
    )
    user = result.scalars().first()

    # 3. Check if user exists AND password is correct
    if not user or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError()

    return user