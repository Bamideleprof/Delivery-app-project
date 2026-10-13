"""
Bank service — list supported banks and verify account names.

Wraps monnify_service with dry-run support so the full rider
bank-verification flow can be exercised without live credentials.
"""

from typing import Final

from app.config import get_settings
from app.services import monnify_service

settings = get_settings()

# ---------- Dry-run data ----------

# A small but representative list of Nigerian banks. Used only when
# BANK_VERIFY_DRY_RUN is True. Codes match Monnify's real codes so
# dry-run and live produce compatible rider profiles.
_DRY_RUN_BANKS: Final[list[dict[str, str]]] = [
    {"name": "Access Bank", "code": "044"},
    {"name": "Fidelity Bank", "code": "070"},
    {"name": "First Bank of Nigeria", "code": "011"},
    {"name": "Guaranty Trust Bank", "code": "058"},
    {"name": "Kuda Microfinance Bank", "code": "50211"},
    {"name": "Opay Digital Services", "code": "999992"},
    {"name": "PalmPay", "code": "999991"},
    {"name": "Stanbic IBTC Bank", "code": "221"},
    {"name": "Sterling Bank", "code": "232"},
    {"name": "Union Bank of Nigeria", "code": "032"},
    {"name": "United Bank For Africa", "code": "033"},
    {"name": "Wema Bank", "code": "035"},
    {"name": "Zenith Bank", "code": "057"},
]


# ---------- Public API ----------

async def list_banks() -> list[dict[str, str]]:
    """
    Return the list of supported banks.

    In dry-run mode, returns a curated local list. In live mode, calls
    Monnify and returns their bank list.
    """
    if settings.BANK_VERIFY_DRY_RUN:
        return list(_DRY_RUN_BANKS)
    return await monnify_service.list_banks()


async def verify_account_name(
    *,
    bank_code: str,
    account_number: str,
) -> str:
    """
    Resolve the account holder's registered name.

    In dry-run mode, returns a deterministic fake so the same input
    always produces the same output (important for testing).

    In live mode, calls Monnify's validate-account endpoint.

    Args:
        bank_code: Bank code (e.g. "058" for GTBank).
        account_number: 10-digit NUBAN account number.

    Returns:
        The resolved account holder name (uppercase).

    Raises:
        monnify_service.MonnifyError: If live verification fails.
    """
    if settings.BANK_VERIFY_DRY_RUN:
        last_four: str = account_number[-4:]
        return f"DRY RUN HOLDER {last_four}"
    return await monnify_service.verify_account_name(
        bank_code=bank_code,
        account_number=account_number,
    )