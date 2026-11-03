"""
Model package.

Re-exports every ORM model and top-level enum so Alembic and app code
can import them from a single, stable location.
"""

from app.models.message import Message, MessageType
from app.models.order import (
    ConfirmationMethod,
    ItemSize,
    Order,
    OrderStatus,
)
from app.models.reserved_account import ReservedAccount
from app.models.rider_profile import (
    ApprovalStatus,
    IDType,
    RiderProfile,
)
from app.models.user import User, UserRole
from app.models.wallet import Wallet
from app.models.wallet_topup import WalletTopup
from app.models.wallet_transaction import (
    BalanceType,
    WalletTransaction,
    WalletTransactionType,
)
from app.models.withdrawal import Withdrawal, WithdrawalStatus
from app.models.rating import Rating
from app.models.support_ticket import SupportTicket
from app.models.support_message import SupportMessage
from app.models.settings import PlatformSettings 

__all__ = [
    # Models
    "User",
    "Wallet",
    "WalletTransaction",
    "WalletTopup",
    "ReservedAccount",
    "RiderProfile",
    "Order",
    "Withdrawal",
    "Message",
    "Rating",
    # Enums
    "UserRole",
    "ApprovalStatus",
    "IDType",
    "OrderStatus",
    "ItemSize",
    "ConfirmationMethod",
    "WalletTransactionType",
    "BalanceType",
    "WithdrawalStatus",
    "MessageType",
    "SupportTicket",
    "SupportMessage",
    "PlatformSettings",
]