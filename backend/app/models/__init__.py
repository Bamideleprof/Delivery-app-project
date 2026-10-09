"""
Model package.

Re-exports every ORM model and top-level enum so Alembic and app code
can import them from a single, stable location.
"""

from app.models.order import (
    ConfirmationMethod,
    ItemSize,
    Order,
    OrderStatus,
)
from app.models.rider_profile import (
    ApprovalStatus,
    IDType,
    RiderProfile,
)
from app.models.user import User, UserRole
from app.models.wallet import Wallet
from app.models.wallet_transaction import (
    BalanceType,
    WalletTransaction,
    WalletTransactionType,
)

__all__ = [
    # Models
    "User",
    "Wallet",
    "WalletTransaction",
    "RiderProfile",
    "Order",
    # Enums
    "UserRole",
    "ApprovalStatus",
    "IDType",
    "OrderStatus",
    "ItemSize",
    "ConfirmationMethod",
    "WalletTransactionType",
    "BalanceType",
]