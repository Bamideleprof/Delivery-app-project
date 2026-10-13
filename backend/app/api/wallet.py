"""
Wallet routes.

Prefix: /{API_VERSION}/wallet

    GET  /wallet                  current balance + lifetime totals
    GET  /wallet/transactions     paginated ledger
    POST /wallet/withdraw         request a payout (rider only)
    GET  /wallet/withdrawals      list this rider's withdrawals
    GET  /wallet/withdrawals/{id} get one withdrawal
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_rider, get_current_user
from app.database import get_db
from app.models.rider_profile import RiderProfile
from app.models.user import User
from app.models.wallet import Wallet
from app.models.wallet_transaction import WalletTransaction
from app.models.withdrawal import Withdrawal
from app.models.wallet_topup import WalletTopup
from app.schemas.rider import BankRead
from app.services import bank_service
from app.schemas.wallet import (
    TransactionRead,
    WalletRead,
    WalletTransactionListResponse,
    WithdrawalRead,
    WithdrawRequest,
    ReservedAccountRead,
    TopupRead,
)
from app.services import wallet_service, withdrawal_service, topup_service

router: APIRouter = APIRouter(prefix="/wallet", tags=["wallet"])


@router.get(
    "",
    response_model=WalletRead,
    summary="Get the current user's wallet.",
)
async def get_my_wallet_endpoint(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WalletRead:
    wallet: Wallet = await wallet_service.get_wallet_by_user_id(db, user.id)
    return WalletRead.model_validate(wallet)


@router.get(
    "/transactions",
    response_model=WalletTransactionListResponse,
    summary="List wallet ledger entries (newest first).",
)
async def list_transactions_endpoint(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> WalletTransactionListResponse:
    wallet: Wallet = await wallet_service.get_wallet_by_user_id(db, user.id)

    count_stmt = (
        select(func.count())
        .select_from(WalletTransaction)
        .where(WalletTransaction.wallet_id == wallet.id)
    )
    count_result = await db.execute(count_stmt)
    total: int = count_result.scalar_one()

    stmt = (
        select(WalletTransaction)
        .where(WalletTransaction.wallet_id == wallet.id)
        .order_by(WalletTransaction.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(stmt)
    rows = list(result.scalars().all())

    return WalletTransactionListResponse(
        items=[TransactionRead.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/withdraw",
    response_model=WithdrawalRead,
    status_code=status.HTTP_201_CREATED,
    summary="Request a withdrawal to your saved bank account (rider only).",
)
async def request_withdrawal_endpoint(
    payload: WithdrawRequest,
    rider_and_profile: Annotated[
        tuple[User, RiderProfile], Depends(get_current_rider)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WithdrawalRead:
    rider, _ = rider_and_profile
    withdrawal: Withdrawal = await withdrawal_service.request_withdrawal(
        db, rider, amount=payload.amount
    )
    return WithdrawalRead.model_validate(withdrawal)


@router.get(
    "/withdrawals",
    response_model=list[WithdrawalRead],
    summary="List withdrawals for the current rider.",
)
async def list_withdrawals_endpoint(
    rider_and_profile: Annotated[
        tuple[User, RiderProfile], Depends(get_current_rider)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[WithdrawalRead]:
    rider, _ = rider_and_profile
    rows, _ = await withdrawal_service.list_rider_withdrawals(
        db, rider, limit=limit, offset=offset
    )
    return [WithdrawalRead.model_validate(r) for r in rows]


@router.get(
    "/withdrawals/{withdrawal_id}",
    response_model=WithdrawalRead,
    summary="Get a single withdrawal (rider only).",
)
async def get_withdrawal_endpoint(
    withdrawal_id: str,
    rider_and_profile: Annotated[
        tuple[User, RiderProfile], Depends(get_current_rider)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WithdrawalRead:
    rider, _ = rider_and_profile
    withdrawal: Withdrawal = await withdrawal_service.get_withdrawal_for_rider(
        db, rider, withdrawal_id
    )
    return WithdrawalRead.model_validate(withdrawal)


@router.post(
    "/topup/initiate",
    response_model=ReservedAccountRead,
    summary="Get or create your permanent virtual account for wallet funding.",
    description=(
        "Returns the bank account number the user should transfer money "
        "to. Any amount sent to this account is automatically credited "
        "to their wallet. The same account is reused for all future "
        "top-ups."
    ),
)
async def initiate_topup_endpoint(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ReservedAccountRead:
    account = await topup_service.ensure_reserved_account(db, user)
    return ReservedAccountRead.model_validate(account)


@router.get(
    "/topups",
    response_model=list[TopupRead],
    summary="List the current user's wallet funding events.",
)
async def list_topups_endpoint(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[TopupRead]:
    stmt = (
        select(WalletTopup)
        .where(WalletTopup.user_id == user.id)
        .order_by(WalletTopup.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(stmt)
    rows = list(result.scalars().all())
    return [TopupRead.model_validate(r) for r in rows]


@router.get(
    "/banks",
    response_model=list[BankRead],
    summary="List supported banks for payouts.",
    description=(
        "Returns the list of Nigerian banks that riders can register "
        "for withdrawals. Populated from Monnify (or a dry-run list)."
    ),
)
async def list_banks_endpoint(
    _user: User = Depends(get_current_user),
) -> list[BankRead]:
    banks = await bank_service.list_banks()
    return [BankRead.model_validate(b) for b in banks]