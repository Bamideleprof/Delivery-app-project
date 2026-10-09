"""
Authentication business logic — signup, login, and user lookups.

This module knows about the database and domain rules. It never touches
HTTP. Errors are raised as subclasses of `AppError` and translated by
the global exception handler in `main.py`.
"""

from sqlalchemy import select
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


class InvalidCredentialsError(AuthenticationError):
    """Raised when a login attempt fails on phone or password."""

    code: str = "invalid_credentials"

    def __init__(self) -> None:
        super().__init__(message="Invalid phone number or password.")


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
    """
    Fetch a user by normalized phone number.

    Args:
        db: Active async database session.
        phone: Normalized phone (234-prefixed, digits only).

    Returns:
        The `User` instance, or None if no match exists.
    """
    statement = select(User).where(User.phone == phone)
    result = await db.execute(statement)
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    """
    Fetch a user by id.

    Args:
        db: Active async database session.
        user_id: The user's UUID as a string.

    Returns:
        The `User` instance, or None if no match exists.
    """
    statement = select(User).where(User.id == user_id)
    result = await db.execute(statement)
    return result.scalar_one_or_none()


async def get_wallet_for_user(db: AsyncSession, user_id: str) -> Wallet:
    """
    Fetch the wallet owned by a given user.

    Args:
        db: Active async database session.
        user_id: The owning user's UUID as a string.

    Returns:
        The `Wallet` instance.

    Raises:
        WalletNotFoundError: If no wallet exists for the user.
    """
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
    phone: str,
    full_name: str,
    password: str,
    role: str,
    email: str | None = None,
) -> tuple[User, Wallet]:
    """
    Register a new user and provision their wallet atomically.

    Args:
        db: Active async database session.
        phone: Normalized Nigerian phone number.
        full_name: User's display name.
        password: Plaintext password (hashed before storage).
        role: Either 'buyer' or 'rider'.
        email: Optional email address.

    Returns:
        A tuple of (User, Wallet) ready for serialization.

    Raises:
        PhoneAlreadyRegisteredError: If the phone number is already taken.
    """
    existing_user: User | None = await get_user_by_phone(db, phone)
    if existing_user is not None:
        raise PhoneAlreadyRegisteredError(phone=phone)

    user: User = User(
        phone=phone,
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role=UserRole(role),
    )
    db.add(user)
    await db.flush()  # assigns user.id

    wallet: Wallet = Wallet(user_id=user.id)
    db.add(wallet)
    await db.flush()

    await db.commit()
    await db.refresh(user)
    await db.refresh(wallet)
    return user, wallet


async def authenticate(
    db: AsyncSession,
    *,
    phone: str,
    password: str,
) -> User:
    """
    Verify credentials and return the matching user.

    Args:
        db: Active async database session.
        phone: Normalized Nigerian phone number.
        password: Plaintext password to verify.

    Returns:
        The authenticated `User`.

    Raises:
        InvalidCredentialsError: If the phone/password combination is wrong.
        InactiveAccountError: If the account exists but is disabled.
    """
    user: User | None = await get_user_by_phone(db, phone)
    if user is None or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError()
    if not user.is_active:
        raise InactiveAccountError()
    return user