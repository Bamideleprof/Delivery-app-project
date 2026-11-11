"""
Wallet top-up business logic.

Two flows:
    - ensure_reserved_account: provision (or return) the user's
      permanent virtual account, used to send money in.
    - record_successful_topup: called from the webhook handler, credits
      the wallet and writes a WalletTopup row (idempotent on
      provider_reference).
"""

import logging
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.exceptions import ExternalServiceError
from app.models.reserved_account import ReservedAccount
from app.models.user import User
from app.models.wallet_topup import WalletTopup
from app.models.wallet_transaction import WalletTransactionType
from app.services import monnify_service, wallet_service

logger = logging.getLogger(__name__)
settings = get_settings()

_DEFAULT_BANK_NAME: Final[str] = "Wema Bank"
_DEFAULT_BANK_CODE: Final[str] = "035"


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def get_reserved_account(
    db: AsyncSession,
    user_id: str,
) -> ReservedAccount | None:
    """Return the user's reserved account, if any."""
    stmt = select(ReservedAccount).where(ReservedAccount.user_id == user_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def ensure_reserved_account(
    db: AsyncSession,
    user: User,
) -> ReservedAccount:
    """
    Return the user's reserved account, creating it if it doesn't exist.

    In dry-run mode, a fake account is generated locally. In live mode,
    Monnify is called to create the account.
    """
    existing: ReservedAccount | None = await get_reserved_account(db, user.id)
    if existing is not None:
        return existing

    account_reference: str = f"USER-{user.id[:8].upper()}"

    if settings.TOPUP_DRY_RUN:
        # Derive a fake 10-digit account number from the UUID. Take digits only
        # so the result looks like a real Nigerian bank account.
        digits_only: str = "".join(c for c in user.id if c.isdigit())
        # Pad if the UUID happens to have fewer than 9 digits (rare, but safe).
        digits_only = (digits_only + "0" * 9)[:9]
        account_number: str = "9" + digits_only
        account = ReservedAccount(
            user_id=user.id,
            account_reference=account_reference,
            bank_code=_DEFAULT_BANK_CODE,
            bank_name=f"{_DEFAULT_BANK_NAME} (dry-run)",
            account_number=account_number,
            account_name=user.full_name.upper(),
            customer_email=user.email or "noreply@example.com",
            customer_name=user.full_name,
        )
        db.add(account)
        await db.commit()
        await db.refresh(account)
        logger.info(
            "Dry-run reserved account created for user %s: %s",
            user.id,
            account_number,
        )
        return account

    # Live mode — call Monnify.
    try:
        response = await monnify_service.create_reserved_account(
            account_reference=f"USER-{user.id[:8]}",
            customer_name=user.full_name,
            customer_email=user.email or "noreply@example.com",
            customer_bvn=user.bvn,  
            customer_nin=user.nin, 
        )
    except ExternalServiceError as exc:
        raise

    accounts: list[dict[str, str]] = response.get("accounts", [])
    if not accounts:
        raise monnify_service.MonnifyError(
            "Monnify returned no accounts for reserved account creation.",
            context={"response": response},
        )

    primary: dict[str, str] = accounts[0]

    account = ReservedAccount(
        user_id=user.id,
        account_reference=response.get("accountReference", account_reference),
        bank_code=primary["bankCode"],
        bank_name=primary["bankName"],
        account_number=primary["accountNumber"],
        account_name=primary["accountName"],
        customer_email=response.get("customerEmail"),
        customer_name=response.get("customerName", user.full_name),
    )
    db.add(account)
    await db.commit()
    await db.refresh(account)
    logger.info(
        "Reserved account created for user %s: %s %s",
        user.id,
        account.bank_name,
        account.account_number,
    )
    return account


async def record_successful_topup(
    db: AsyncSession,
    *,
    virtual_account_number: str,
    amount: Decimal,
    provider_reference: str,
    sender_name: str | None = None,
    sender_bank: str | None = None,
    sender_account_number: str | None = None,
) -> WalletTopup | None:
    """
    Credit a user's wallet for a successful incoming transfer.

    Idempotent: if a WalletTopup with the same provider_reference
    already exists, returns None and does nothing.
    """
    # Idempotency check
    existing_stmt = select(WalletTopup).where(
        WalletTopup.provider_reference == provider_reference
    )
    existing_result = await db.execute(existing_stmt)
    if existing_result.scalar_one_or_none() is not None:
        logger.info(
            "Topup webhook duplicate — reference %s already processed.",
            provider_reference,
        )
        return None

    # Find the reserved account
    account_stmt = select(ReservedAccount).where(
        ReservedAccount.account_number == virtual_account_number
    )
    account_result = await db.execute(account_stmt)
    account: ReservedAccount | None = account_result.scalar_one_or_none()
    if account is None:
        logger.warning(
            "Topup webhook for unknown virtual account %s — ignoring.",
            virtual_account_number,
        )
        return None

    # Credit the wallet (also writes the ledger row)
    await wallet_service.credit_available(
        db,
        user_id=account.user_id,
        amount=amount,
        tx_type=WalletTransactionType.TOPUP,
        description=(
            f"Wallet top-up via {sender_bank or 'bank transfer'} "
            f"from {sender_name or 'unknown sender'}"
        ),
    )

    topup = WalletTopup(
        user_id=account.user_id,
        amount=amount,
        provider="monnify",
        provider_reference=provider_reference,
        sender_name=sender_name,
        sender_bank=sender_bank,
        sender_account_number=sender_account_number,
        virtual_account_number=virtual_account_number,
    )
    db.add(topup)
    await db.flush()
    logger.info(
        "Wallet topup recorded for user %s: ₦%s (ref=%s)",
        account.user_id,
        amount,
        provider_reference,
    )
    return topup