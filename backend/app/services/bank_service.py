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


# Codes of mainstream banks we want to show in the UI.
# The live Monnify list includes hundreds of obscure microfinance
# banks that would clutter the dropdown.
_MAINSTREAM_BANK_CODES: Final[frozenset[str]] = frozenset({
    "044",     # Access
    "063",     # Access (Diamond)
    "035",     # Wema/ALAT
    "057",     # Zenith
    "011",     # First Bank
    "058",     # GTBank
    "033",     # UBA
    "032",     # Union
    "070",     # Fidelity
    "232",     # Sterling
    "221",     # Stanbic IBTC
    "214",     # FCMB
    "030",     # Heritage
    "301",     # Jaiz
    "082",     # Keystone
    "101",     # Providus
    "076",     # Polaris
    "068",     # Standard Chartered
    "039",     # Stanbic (alternate)
    "050",     # Ecobank
    "084",     # Enterprise
    "023",     # Citibank
    "302",     # TAJ Bank
    "303",     # Lotus Bank
    "999991",  # PalmPay
    "999992",  # Opay
    "999993",  # Moniepoint
    "090267",  # Kuda
    "50515",   # Moniepoint (alternate)
    "100004",  # V Bank
    "100033",  # Sparkle
})


async def list_banks() -> list[dict[str, str]]:
    """
    Return the list of supported banks.

    In dry-run mode, returns a curated local list. In live mode, calls
    Monnify and filters to a set of mainstream banks so the UI stays
    clean. Falls back to the dry-run list if Monnify returns nothing
    usable.
    """
    if settings.BANK_VERIFY_DRY_RUN:
        return list(_DRY_RUN_BANKS)

    live_banks = await monnify_service.list_banks()
    filtered: list[dict[str, str]] = [
        {"name": b["name"], "code": b["code"]}
        for b in live_banks
        if str(b.get("code", "")) in _MAINSTREAM_BANK_CODES
    ]

    # Safety net: if filter is too aggressive, fall back to the full list.
    return filtered if filtered else [
        {"name": b["name"], "code": b["code"]} for b in live_banks
    ]


async def verify_account_name(
    *,
    bank_code: str,
    account_number: str,
) -> str:
    """
    Resolve the account holder's registered name.

    In dry-run mode, returns a deterministic fake so the same input
    always produces the same output (important for testing).

    In live mode, calls Monnify's v2 validate-account endpoint.

    Args:
        bank_code: Bank code (e.g. "058" for GTBank).
        account_number: 10-digit NUBAN account number.

    Returns:
        The resolved account holder name (uppercase).

    Raises:
        monnify_service.MonnifyError: If live verification fails.
        ValidationError: If the account cannot be found.
    """
    if settings.BANK_VERIFY_DRY_RUN:
        last_four: str = account_number[-4:]
        return f"DRY RUN HOLDER {last_four}"

    try:
        return await monnify_service.verify_account_name(
            bank_code=bank_code,
            account_number=account_number,
        )
    except monnify_service.MonnifyError as exc:
        # Surface a cleaner message for 404 (account not found).
        if exc.context.get("status") == 404:
            from app.core.exceptions import ValidationError
            raise ValidationError(
                "Could not resolve that account. Check the number and bank."
            )
        raise


# async def verify_account_name(
#     *,
#     bank_code: str,
#     account_number: str,
# ) -> str:
#     """
#     Resolve the account holder's registered name.

#     In dry-run mode, returns a deterministic fake so the same input
#     always produces the same output (important for testing).

#     In live mode, calls Monnify's validate-account endpoint.

#     Args:
#         bank_code: Bank code (e.g. "058" for GTBank).
#         account_number: 10-digit NUBAN account number.

#     Returns:
#         The resolved account holder name (uppercase).

#     Raises:
#         monnify_service.MonnifyError: If live verification fails.
#     """
#     if settings.BANK_VERIFY_DRY_RUN:
#         last_four: str = account_number[-4:]
#         return f"DRY RUN HOLDER {last_four}"
#     return await monnify_service.verify_account_name(
#         bank_code=bank_code,
#         account_number=account_number,
#     )