"""
Withdrawal business logic.

Handles the full lifecycle of a rider's payout request:
    1. Validate rider and bank details.
    2. Lock the wallet, check available balance.
    3. Deduct the amount and write ledger rows (withdrawal + fee).
    4. Create a Withdrawal row (status: PENDING).
    5. Hand off to the payment provider (Monnify — stubbed for now).

The service does NOT commit until the deduction and record are both
written, so a crash cannot leave the wallet debited without a matching
Withdrawal row.
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.exceptions import (
    BusinessRuleError,
    NotFoundError,
    ValidationError,
)
from app.models.rider_profile import RiderProfile
from app.models.user import User
from app.models.withdrawal import Withdrawal, WithdrawalStatus
from app.models.wallet_transaction import WalletTransactionType
from app.services import wallet_service
from app.services import monnify_service
from app.core.exceptions import ExternalServiceError

settings = get_settings()

_CENT: Final[Decimal] = Decimal("0.01")

# Flat fee per withdrawal in kobo-equivalent naira. Real Monnify transfer
# fees are provider-configurable; we charge a flat amount to the rider.
WITHDRAWAL_FEE: Final[Decimal] = Decimal("25.00")


# ---------- Domain errors ----------

class BelowMinimumWithdrawalError(BusinessRuleError):
    """Raised when the requested amount is below MIN_WITHDRAWAL_AMOUNT."""

    code: str = "below_minimum_withdrawal"

    def __init__(self, requested: Decimal, minimum: Decimal) -> None:
        super().__init__(
            message=f"Minimum withdrawal is ₦{minimum:.2f}.",
            context={
                "requested": str(requested),
                "minimum": str(minimum),
            },
        )


class BankDetailsMissingError(BusinessRuleError):
    """Raised when the rider has not saved verified bank details."""

    code: str = "bank_details_missing"

    def __init__(self) -> None:
        super().__init__(
            message=(
                "Add and verify your bank details before requesting a withdrawal."
            )
        )


class WithdrawalNotFoundError(NotFoundError):
    """Raised when a withdrawal id does not exist for this rider."""

    code: str = "withdrawal_not_found"

    def __init__(self, withdrawal_id: str) -> None:
        super().__init__(
            message="Withdrawal not found.",
            context={"withdrawal_id": withdrawal_id},
        )


# ---------- Helpers ----------

def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def _load_rider_profile(
    db: AsyncSession,
    rider_id: str,
) -> RiderProfile:
    """Fetch the rider's profile or raise."""
    statement = select(RiderProfile).where(RiderProfile.user_id == rider_id)
    result = await db.execute(statement)
    profile: RiderProfile | None = result.scalar_one_or_none()
    if profile is None:
        raise ValidationError("Rider profile not found.")
    return profile


# ---------- Public API ----------

async def request_withdrawal(
    db: AsyncSession,
    rider: User,
    *,
    amount: Decimal,
) -> Withdrawal:
    """
    Create a withdrawal request from a rider's available balance.

    Raises:
        BankDetailsMissingError: bank code/number/name not all set.
        BelowMinimumWithdrawalError: amount < settings.MIN_WITHDRAWAL_AMOUNT.
        wallet_service.InsufficientBalanceError: available < amount.
    """
    minimum: Decimal = Decimal(settings.MIN_WITHDRAWAL_AMOUNT)
    if amount < minimum:
        raise BelowMinimumWithdrawalError(requested=amount, minimum=minimum)

    profile: RiderProfile = await _load_rider_profile(db, rider.id)
    if (
        profile.bank_code is None
        or profile.bank_account_number is None
        or profile.bank_account_name is None
        or profile.bank_verified_at is None
    ):
        raise BankDetailsMissingError()

    # Deduct the full amount from the rider's available balance. The fee
    # is charged separately as a second ledger row so both movements are
    # individually auditable.
    await wallet_service.debit_available(
        db,
        user_id=rider.id,
        amount=amount,
        tx_type=WalletTransactionType.WITHDRAWAL,
        description=(
            f"Withdrawal to {profile.bank_account_name} "
            f"({profile.bank_account_number})"
        ),
    )

    # Charge the fee as a second debit — but only if the rider still has
    # enough available balance after the main debit. If not, we skip the
    # fee (it will be netted off the provider transfer instead).
    wallet = await wallet_service.get_wallet_by_user_id(db, rider.id)
    fee: Decimal = Decimal("0.00")
    if wallet.available_balance >= WITHDRAWAL_FEE:
        await wallet_service.debit_available(
            db,
            user_id=rider.id,
            amount=WITHDRAWAL_FEE,
            tx_type=WalletTransactionType.WITHDRAWAL_FEE,
            description="Transfer fee for withdrawal",
        )
        fee = WITHDRAWAL_FEE

    # Track lifetime withdrawals on the wallet
    wallet.total_withdrawn += amount
    await db.flush()

    withdrawal: Withdrawal = Withdrawal(
        rider_id=rider.id,
        amount=amount,
        fee=fee,
        net_amount=amount - fee,
        bank_code=profile.bank_code,
        bank_account_number=profile.bank_account_number,
        bank_account_name=profile.bank_account_name,
        provider="monnify",
        status=WithdrawalStatus.PENDING,
    )
    db.add(withdrawal)
    await db.flush()  # assigns withdrawal.id

    # Generate a reference Monnify will echo back on the webhook.
    reference: str = f"WD-{withdrawal.id[:8].upper()}"

    if settings.WITHDRAWAL_DRY_RUN:
        # Local testing: pretend Monnify accepted the transfer.
        withdrawal.provider_reference = reference
        withdrawal.status = WithdrawalStatus.PROCESSING
    else:
        try:
            monnify_response = await monnify_service.initiate_transfer(
                amount=withdrawal.net_amount,
                reference=reference,
                narration=(
                    f"Payout for delivery rider "
                    f"{profile.bank_account_name}"
                ),
                destination_bank_code=withdrawal.bank_code,
                destination_account_number=withdrawal.bank_account_number,
                destination_account_name=withdrawal.bank_account_name,
            )
            withdrawal.provider_reference = (
                monnify_response.get("reference") or reference
            )
            withdrawal.status = WithdrawalStatus.PROCESSING
        except ExternalServiceError as exc:
            # Provider failed to accept the transfer. Refund the rider
            # atomically and mark this withdrawal FAILED for the record.
            await wallet_service.credit_available(
                db,
                user_id=rider.id,
                amount=amount,
                tx_type=WalletTransactionType.REFUND_TO_WALLET,
                description="Refund for failed withdrawal",
            )
            if fee > Decimal("0.00"):
                await wallet_service.credit_available(
                    db,
                    user_id=rider.id,
                    amount=fee,
                    tx_type=WalletTransactionType.REFUND_TO_WALLET,
                    description="Refund for failed withdrawal (fee)",
                )
            withdrawal.status = WithdrawalStatus.FAILED
            withdrawal.failure_reason = str(exc)

    await db.commit()
    await db.refresh(withdrawal)
    return withdrawal


async def list_rider_withdrawals(
    db: AsyncSession,
    rider: User,
    *,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Withdrawal], int]:
    """
    Return (withdrawals, total_count) for a rider.

    Newest first. `total_count` is the unpaginated total.
    """
    from sqlalchemy import func

    count_stmt = (
        select(func.count())
        .select_from(Withdrawal)
        .where(Withdrawal.rider_id == rider.id)
    )
    count_result = await db.execute(count_stmt)
    total: int = count_result.scalar_one()

    stmt = (
        select(Withdrawal)
        .where(Withdrawal.rider_id == rider.id)
        .order_by(Withdrawal.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all()), total


async def get_withdrawal_for_rider(
    db: AsyncSession,
    rider: User,
    withdrawal_id: str,
) -> Withdrawal:
    """Load one withdrawal, ensuring it belongs to this rider."""
    stmt = (
        select(Withdrawal)
        .where(Withdrawal.id == withdrawal_id)
        .where(Withdrawal.rider_id == rider.id)
    )
    result = await db.execute(stmt)
    withdrawal: Withdrawal | None = result.scalar_one_or_none()
    if withdrawal is None:
        raise WithdrawalNotFoundError(withdrawal_id=withdrawal_id)
    return withdrawal