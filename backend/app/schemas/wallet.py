"""
Pydantic schemas for the Wallet model.

Balances are Decimal — never floats — so money math is exact.
"""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class WalletRead(BaseModel):
    """
    Public representation of a wallet.

    `available_balance` — funds the user can spend or withdraw.
    `pending_balance`   — funds held until delivery is confirmed (riders only).
    """

    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Wallet UUID.")
    user_id: str = Field(..., description="Owner user UUID.")
    available_balance: Decimal = Field(..., description="Spendable/withdrawable balance.")
    pending_balance: Decimal = Field(..., description="Held balance awaiting confirmation.")
    total_funded: Decimal = Field(..., description="Lifetime total of top-ups.")
    total_spent: Decimal = Field(..., description="Lifetime total of outgoing payments.")
    total_earned: Decimal = Field(..., description="Lifetime total of trip earnings.")
    total_refunded: Decimal = Field(..., description="Lifetime total of refunds received.")
    total_withdrawn: Decimal = Field(..., description="Lifetime total of withdrawals.")
    created_at: datetime = Field(..., description="Wallet creation timestamp (UTC).")
    
    
class TransactionRead(BaseModel):
    """One row from the wallet ledger, as returned to the API."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    type: str
    balance_type: str
    amount: Decimal
    balance_after: Decimal
    reference: str | None
    description: str | None
    order_id: str | None
    created_at: datetime


class WalletTransactionListResponse(BaseModel):
    """Paginated ledger for a wallet."""

    items: list[TransactionRead]
    total: int
    limit: int
    offset: int


class WithdrawRequest(BaseModel):
    """Payload for POST /wallet/withdraw."""

    amount: Decimal = Field(..., gt=Decimal("0"))

    @field_validator("amount")
    @classmethod
    def amount_has_two_decimals(cls, value: Decimal) -> Decimal:
        if value != value.quantize(Decimal("0.01")):
            raise ValueError("Amount must have at most 2 decimal places.")
        return value


class WithdrawalRead(BaseModel):
    """A single withdrawal as returned to the rider."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    rider_id: str
    amount: Decimal
    fee: Decimal
    net_amount: Decimal
    bank_code: str
    bank_account_number: str
    bank_account_name: str
    provider: str
    provider_reference: str | None
    status: str
    failure_reason: str | None
    created_at: datetime
    completed_at: datetime | None
    

class ReservedAccountRead(BaseModel):
    """A user's permanent virtual account for wallet funding."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    bank_name: str
    bank_code: str
    account_number: str
    account_name: str
    created_at: datetime


class TopupRead(BaseModel):
    """A single funding event."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    amount: Decimal
    provider: str
    provider_reference: str
    sender_name: str | None
    sender_bank: str | None
    virtual_account_number: str
    created_at: datetime