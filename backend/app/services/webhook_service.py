"""
Webhook event handling.

Called from api/webhooks.py once the Monnify signature is verified.
Dispatches on `eventType` and updates the local database accordingly.

Currently handled:
    - SUCCESSFUL_DISBURSEMENT   → withdrawal success
    - FAILED_DISBURSEMENT       → withdrawal failed, rider refunded
    - REVERSED_DISBURSEMENT     → withdrawal reversed, rider refunded

Incoming-payment events (SUCCESSFUL_TRANSACTION for wallet top-ups)
come in a later batch.
"""

import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.withdrawal import Withdrawal, WithdrawalStatus
from app.models.wallet_transaction import WalletTransactionType
from app.services import wallet_service, topup_service

logger = logging.getLogger(__name__)

# ---------- Event names ----------

EVENT_SUCCESSFUL_DISBURSEMENT: Final[str] = "SUCCESSFUL_DISBURSEMENT"
EVENT_FAILED_DISBURSEMENT: Final[str] = "FAILED_DISBURSEMENT"
EVENT_REVERSED_DISBURSEMENT: Final[str] = "REVERSED_DISBURSEMENT"
EVENT_SUCCESSFUL_TRANSACTION: Final[str] = "SUCCESSFUL_TRANSACTION"

# ---------- Helpers ----------

def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def _find_withdrawal_by_reference(
    db: AsyncSession,
    reference: str,
) -> Withdrawal | None:
    """
    Look up a withdrawal by the `reference` Monnify echoes back.

    Falls back to matching on `provider_reference` if `reference` is empty.
    """
    stmt = select(Withdrawal).where(Withdrawal.provider_reference == reference)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def _refund_rider_for_failed_withdrawal(
    db: AsyncSession,
    withdrawal: Withdrawal,
    reason: str,
) -> None:
    """
    Credit back the rider's available balance after a failed transfer.

    Refunds both the requested amount and the fee — the rider should not
    lose a naira for a transfer that never left the platform.
    """
    await wallet_service.credit_available(
        db,
        user_id=withdrawal.rider_id,
        amount=withdrawal.amount,
        tx_type=WalletTransactionType.REFUND_TO_WALLET,
        description=f"Refund for failed withdrawal {withdrawal.id[:8]}",
    )
    if withdrawal.fee > Decimal("0.00"):
        await wallet_service.credit_available(
            db,
            user_id=withdrawal.rider_id,
            amount=withdrawal.fee,
            tx_type=WalletTransactionType.REFUND_TO_WALLET,
            description=(
                f"Refund of withdrawal fee for {withdrawal.id[:8]}"
            ),
        )
    # Keep the lifetime withdrawal total accurate — reverse it.
    wallet = await wallet_service.get_wallet_by_user_id(db, withdrawal.rider_id)
    wallet.total_withdrawn = max(
        wallet.total_withdrawn - withdrawal.amount,
        Decimal("0.00"),
    )
    withdrawal.status = WithdrawalStatus.FAILED
    withdrawal.failure_reason = reason
    withdrawal.completed_at = _now()
    await db.flush()


# ---------- Dispatch ----------

async def handle_event(
    db: AsyncSession,
    event_type: str,
    event_data: dict[str, Any],
) -> None:
    """
    Dispatch a Monnify webhook event to the correct handler.
    """
    if event_type == EVENT_SUCCESSFUL_TRANSACTION:
        await _handle_successful_transaction(db, event_data)
        return

    if event_type in (
        EVENT_SUCCESSFUL_DISBURSEMENT,
        EVENT_FAILED_DISBURSEMENT,
        EVENT_REVERSED_DISBURSEMENT,
    ):
        await _handle_disbursement(db, event_type, event_data)
        return

    logger.info("Webhook event %s ignored.", event_type)


async def _handle_successful_transaction(
    db: AsyncSession,
    event_data: dict[str, Any],
) -> None:
    """
    Handle an incoming payment to a reserved account.

    Expected fields in event_data (Monnify's shape):
        amountPaid / amount
        transactionReference
        paymentReference (sometimes)
        destinationAccountNumber
        payerName / senderName
        payerBankName / senderBank
        payerAccountNumber / senderAccountNumber
    """
    virtual_account: str = (
        event_data.get("destinationAccountNumber")
        or event_data.get("reservedAccountNumber")
        or ""
    )
    reference: str = (
        event_data.get("transactionReference")
        or event_data.get("paymentReference")
        or ""
    )
    amount_raw = event_data.get("amountPaid") or event_data.get("amount") or 0

    if not virtual_account or not reference:
        logger.warning(
            "SUCCESSFUL_TRANSACTION missing account or reference: %s",
            event_data,
        )
        return

    await topup_service.record_successful_topup(
        db,
        virtual_account_number=virtual_account,
        amount=Decimal(str(amount_raw)),
        provider_reference=reference,
        sender_name=event_data.get("payerName") or event_data.get("senderName"),
        sender_bank=event_data.get("payerBankName") or event_data.get("senderBank"),
        sender_account_number=(
            event_data.get("payerAccountNumber")
            or event_data.get("senderAccountNumber")
        ),
    )


async def _handle_disbursement(
    db: AsyncSession,
    event_type: str,
    event_data: dict[str, Any],
) -> None:
    """
    Handle a disbursement (payout) event — original withdrawal logic.
    """
    reference: str = (
        event_data.get("reference")
        or event_data.get("transactionReference")
        or ""
    )
    if not reference:
        logger.warning(
            "Webhook %s has no reference in eventData; ignoring.", event_type
        )
        return

    withdrawal: Withdrawal | None = await _find_withdrawal_by_reference(
        db, reference
    )
    if withdrawal is None:
        logger.warning(
            "Webhook %s: no withdrawal matches reference %s",
            event_type,
            reference,
        )
        return

    if withdrawal.status in (
        WithdrawalStatus.SUCCESS,
        WithdrawalStatus.FAILED,
    ):
        logger.info(
            "Webhook %s: withdrawal %s already %s — skipping.",
            event_type,
            withdrawal.id,
            withdrawal.status.value,
        )
        return

    if event_type == EVENT_SUCCESSFUL_DISBURSEMENT:
        withdrawal.status = WithdrawalStatus.SUCCESS
        withdrawal.completed_at = _now()
        await db.flush()
        logger.info(
            "Withdrawal %s marked SUCCESS (ref=%s)", withdrawal.id, reference
        )
    else:
        reason: str = (
            event_data.get("reason")
            or event_data.get("statusReason")
            or f"Monnify reported {event_type}"
        )
        await _refund_rider_for_failed_withdrawal(db, withdrawal, reason)
        logger.info(
            "Withdrawal %s FAILED + refunded (ref=%s, reason=%s)",
            withdrawal.id,
            reference,
            reason,
        )