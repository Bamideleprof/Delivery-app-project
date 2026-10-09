"""
Pydantic schemas for the Wallet model.

Balances are Decimal — never floats — so money math is exact.
"""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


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