"""
Wallet business logic — balance mutations with ledger writes.

Every mutation here:
    1. Locks the wallet row with SELECT ... FOR UPDATE.
    2. Updates the balance field.
    3. Inserts a WalletTransaction row capturing the new balance.

Functions flush but never commit. The caller (order_service,
withdrawal_service, etc.) owns the transaction boundary so multiple
mutations can be grouped into a single atomic unit.
"""

from decimal import Decimal
from typing import Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models.wallet import Wallet
from app.models.wallet_transaction import (
    BalanceType,
    WalletTransaction,
    WalletTransactionType,
)

_ZERO: Final[Decimal] = Decimal("0.00")


# ---------- Domain errors ----------

class WalletNotFoundError(NotFoundError):
    """Raised when a user has no wallet row (data integrity issue)."""

    code: str = "wallet_not_found"

    def __init__(self, user_id: str) -> None:
        super().__init__(
            message="Wallet not found for user.",
            context={"user_id": user_id},
        )


class InsufficientBalanceError(BusinessRuleError):
    """Raised when a debit would take available balance below zero."""

    code: str = "insufficient_balance"

    def __init__(self, required: Decimal, available: Decimal) -> None:
        super().__init__(
            message="Insufficient available balance.",
            context={
                "required": str(required),
                "available": str(available),
            },
        )


class PendingBalanceError(BusinessRuleError):
    """Raised when pending balance is smaller than an operation needs."""

    code: str = "pending_balance_mismatch"


# ---------- Lookups ----------

async def get_wallet_by_user_id(
    db: AsyncSession,
    user_id: str,
) -> Wallet:
    """
    Load a wallet without locking — use for reads only.

    Raises:
        WalletNotFoundError: If no wallet exists for the user.
    """
    statement = select(Wallet).where(Wallet.user_id == user_id)
    result = await db.execute(statement)
    wallet: Wallet | None = result.scalar_one_or_none()
    if wallet is None:
        raise WalletNotFoundError(user_id=user_id)
    return wallet


async def _lock_wallet(db: AsyncSession, user_id: str) -> Wallet:
    """
    Load a wallet with SELECT ... FOR UPDATE.

    Must be called inside a transaction. Serializes concurrent balance
    mutations on the same wallet.
    """
    statement = (
        select(Wallet)
        .where(Wallet.user_id == user_id)
        .with_for_update()
    )
    result = await db.execute(statement)
    wallet: Wallet | None = result.scalar_one_or_none()
    if wallet is None:
        raise WalletNotFoundError(user_id=user_id)
    return wallet


# ---------- Internal ledger writer ----------

def _write_ledger_row(
    db: AsyncSession,
    *,
    wallet: Wallet,
    user_id: str,
    order_id: str | None,
    tx_type: WalletTransactionType,
    balance_type: BalanceType,
    amount: Decimal,
    balance_after: Decimal,
    description: str | None = None,
) -> None:
    """
    Insert a WalletTransaction row.

    Caller is responsible for having already updated the wallet's
    balance field. This function does not flush.
    """
    transaction: WalletTransaction = WalletTransaction(
        wallet_id=wallet.id,
        user_id=user_id,
        order_id=order_id,
        type=tx_type,
        balance_type=balance_type,
        amount=amount,
        balance_after=balance_after,
        description=description,
    )
    db.add(transaction)


# ---------- Balance mutations ----------

async def credit_available(
    db: AsyncSession,
    *,
    user_id: str,
    amount: Decimal,
    tx_type: WalletTransactionType,
    order_id: str | None = None,
    description: str | None = None,
) -> Decimal:
    """
    Add to a user's available balance.

    Args:
        db: Active async session.
        user_id: Owner of the wallet.
        amount: Positive decimal to credit.
        tx_type: Ledger classification (e.g. TOPUP, REFUND_TO_WALLET).
        order_id: Optional order this credit relates to.
        description: Human-readable note stored in the ledger.

    Returns:
        The wallet's new available balance.

    Raises:
        BusinessRuleError: If amount is not positive.
        WalletNotFoundError: If the user has no wallet.
    """
    if amount <= _ZERO:
        raise BusinessRuleError("Credit amount must be positive.")

    wallet: Wallet = await _lock_wallet(db, user_id)
    wallet.available_balance += amount
    wallet.total_funded += amount

    _write_ledger_row(
        db,
        wallet=wallet,
        user_id=user_id,
        order_id=order_id,
        tx_type=tx_type,
        balance_type=BalanceType.AVAILABLE,
        amount=amount,
        balance_after=wallet.available_balance,
        description=description,
    )
    await db.flush()
    return wallet.available_balance


async def debit_available(
    db: AsyncSession,
    *,
    user_id: str,
    amount: Decimal,
    tx_type: WalletTransactionType,
    order_id: str | None = None,
    description: str | None = None,
) -> Decimal:
    """
    Subtract from a user's available balance.

    Raises:
        BusinessRuleError: If amount is not positive.
        InsufficientBalanceError: If available_balance < amount.
    """
    if amount <= _ZERO:
        raise BusinessRuleError("Debit amount must be positive.")

    wallet: Wallet = await _lock_wallet(db, user_id)
    if wallet.available_balance < amount:
        raise InsufficientBalanceError(
            required=amount,
            available=wallet.available_balance,
        )
    wallet.available_balance -= amount
    wallet.total_spent += amount

    _write_ledger_row(
        db,
        wallet=wallet,
        user_id=user_id,
        order_id=order_id,
        tx_type=tx_type,
        balance_type=BalanceType.AVAILABLE,
        amount=-amount,
        balance_after=wallet.available_balance,
        description=description,
    )
    await db.flush()
    return wallet.available_balance


async def credit_pending(
    db: AsyncSession,
    *,
    user_id: str,
    amount: Decimal,
    order_id: str,
    description: str | None = None,
) -> Decimal:
    """
    Add to a rider's pending balance (used on order payment).

    Returns the new pending balance.
    """
    if amount <= _ZERO:
        raise BusinessRuleError("Pending credit amount must be positive.")

    wallet: Wallet = await _lock_wallet(db, user_id)
    wallet.pending_balance += amount

    _write_ledger_row(
        db,
        wallet=wallet,
        user_id=user_id,
        order_id=order_id,
        tx_type=WalletTransactionType.TRIP_PENDING,
        balance_type=BalanceType.PENDING,
        amount=amount,
        balance_after=wallet.pending_balance,
        description=description or "Pending trip credit.",
    )
    await db.flush()
    return wallet.pending_balance


async def release_pending(
    db: AsyncSession,
    *,
    user_id: str,
    amount: Decimal,
    order_id: str,
) -> tuple[Decimal, Decimal]:
    """
    Move funds from pending → available (called on delivery confirmation).

    Writes two ledger rows: a negative on pending and a positive on
    available, so the movement is fully auditable.

    Returns:
        (new_pending_balance, new_available_balance)

    Raises:
        PendingBalanceError: If the rider's pending balance is less than
            the requested release amount.
    """
    if amount <= _ZERO:
        raise BusinessRuleError("Release amount must be positive.")

    wallet: Wallet = await _lock_wallet(db, user_id)
    if wallet.pending_balance < amount:
        raise PendingBalanceError(
            message="Pending balance is less than the release amount.",
            context={
                "pending": str(wallet.pending_balance),
                "requested": str(amount),
            },
        )
    wallet.pending_balance -= amount
    wallet.available_balance += amount
    wallet.total_earned += amount

    _write_ledger_row(
        db,
        wallet=wallet,
        user_id=user_id,
        order_id=order_id,
        tx_type=WalletTransactionType.TRIP_COMPLETED,
        balance_type=BalanceType.PENDING,
        amount=-amount,
        balance_after=wallet.pending_balance,
        description="Delivery confirmed — pending released.",
    )
    _write_ledger_row(
        db,
        wallet=wallet,
        user_id=user_id,
        order_id=order_id,
        tx_type=WalletTransactionType.TRIP_COMPLETED,
        balance_type=BalanceType.AVAILABLE,
        amount=amount,
        balance_after=wallet.available_balance,
        description="Delivery confirmed — credited to available.",
    )
    await db.flush()
    return wallet.pending_balance, wallet.available_balance


async def reverse_pending(
    db: AsyncSession,
    *,
    user_id: str,
    amount: Decimal,
    order_id: str,
    description: str | None = None,
) -> Decimal:
    """
    Remove funds from pending (used when an order fails or is disputed).

    Safe against over-reversal: if pending is smaller than `amount`,
    the operation reduces pending to zero rather than going negative.

    Returns:
        The rider's new pending balance.
    """
    if amount <= _ZERO:
        raise BusinessRuleError("Reverse amount must be positive.")

    wallet: Wallet = await _lock_wallet(db, user_id)
    actual: Decimal = min(amount, wallet.pending_balance)
    wallet.pending_balance -= actual

    _write_ledger_row(
        db,
        wallet=wallet,
        user_id=user_id,
        order_id=order_id,
        tx_type=WalletTransactionType.TRIP_REVERSED,
        balance_type=BalanceType.PENDING,
        amount=-actual,
        balance_after=wallet.pending_balance,
        description=description or "Delivery failed — pending credit reversed.",
    )
    await db.flush()
    return wallet.pending_balance


async def refund_to_buyer(
    db: AsyncSession,
    *,
    user_id: str,
    amount: Decimal,
    order_id: str,
    description: str | None = None,
) -> Decimal:
    """
    Credit a buyer's available balance with a refund.

    Wraps `credit_available` with the correct ledger type so refunds are
    easy to filter in reporting.
    """
    new_balance: Decimal = await credit_available(
        db,
        user_id=user_id,
        amount=amount,
        tx_type=WalletTransactionType.REFUND_TO_WALLET,
        order_id=order_id,
        description=description or "Refund for failed delivery.",
    )
    # Update lifetime refund total separately (it is not covered by
    # credit_available, which tracks funding inflow only).
    wallet: Wallet = await _lock_wallet(db, user_id)
    wallet.total_refunded += amount
    await db.flush()
    return new_balance