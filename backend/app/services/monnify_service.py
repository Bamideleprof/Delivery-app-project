"""
Monnify API client.

Handles:
    - OAuth token acquisition (cached until expiry — 1800s).
    - Bank account name verification.
    - Bank list lookup.
    - Single transfer initiation (disbursement) with mandatory
      destinationAccountName.
    - OTP submission for MFA-enabled accounts.
    - Webhook signature verification (production only).
"""

import base64
import hashlib
import hmac
import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Final

import httpx

from app.config import get_settings
from app.core.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)
settings = get_settings()

# ---------- Constants ----------

_TOKEN_PATH: Final[str] = "/api/v1/auth/login"
_BANKS_PATH: Final[str] = "/api/v1/banks"
_VALIDATE_ACCOUNT_PATH: Final[str] = "/api/v2/disbursements/account/validate"
_SINGLE_TRANSFER_PATH: Final[str] = "/api/v2/disbursements/single"
_AUTHORIZE_TRANSFER_PATH: Final[str] = "/api/v2/disbursements/single/validate-otp"
_RESERVED_ACCOUNT_PATH: Final[str] = "/api/v2/bank-transfer/reserved-accounts"

_TOKEN_EXPIRY_BUFFER_SECONDS: Final[int] = 60

# In-memory token cache
_cached_token: str | None = None
_token_expires_at: datetime | None = None


# ---------- Errors ----------

class MonnifyError(ExternalServiceError):
    """Raised when the Monnify API returns an error."""

    code: str = "monnify_error"

    def __init__(self, message: str, context: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, context=context or {})


class MonnifyMFAPendingError(MonnifyError):
    """
    Raised when Monnify returns PENDING_AUTHORIZATION.

    The transfer will only complete after the OTP (emailed to the
    merchant's registered email) is submitted via authorize_transfer_otp.
    """

    code: str = "monnify_mfa_pending"

    def __init__(self, reference: str, provider_reference: str) -> None:
        super().__init__(
            message="Transfer pending MFA authorization.",
            context={
                "reference": reference,
                "provider_reference": provider_reference,
            },
        )


# ---------- Helpers ----------

def _auth_header() -> str:
    raw: bytes = f"{settings.MONNIFY_API_KEY}:{settings.MONNIFY_SECRET_KEY}".encode("utf-8")
    return "Basic " + base64.b64encode(raw).decode("utf-8")


def _is_configured() -> bool:
    return all([
        settings.MONNIFY_API_KEY,
        settings.MONNIFY_SECRET_KEY,
        settings.MONNIFY_CONTRACT_CODE,
    ])


def _assert_configured() -> None:
    if not _is_configured():
        raise MonnifyError(
            "Monnify credentials are not configured.",
            context={"monnify_env": settings.MONNIFY_ENV},
        )


async def _get_access_token() -> str:
    """
    Fetch (or return cached) Monnify access token.

    Monnify tokens expire in 1800 seconds (30 minutes). We refresh
    60 seconds before expiry.
    """
    global _cached_token, _token_expires_at

    now: datetime = datetime.now(timezone.utc)
    if _cached_token and _token_expires_at and _token_expires_at > now:
        return _cached_token

    async with httpx.AsyncClient(
        base_url=settings.MONNIFY_BASE_URL,
        timeout=settings.MONNIFY_TIMEOUT_SECONDS,
    ) as client:
        response = await client.post(
            _TOKEN_PATH,
            headers={"Authorization": _auth_header()},
        )

    if response.status_code != 200:
        raise MonnifyError(
            "Failed to authenticate with Monnify.",
            context={"status": response.status_code, "body": response.text[:500]},
        )

    payload: dict[str, Any] = response.json()
    if not payload.get("requestSuccessful"):
        raise MonnifyError(
            "Monnify auth request was not successful.",
            context={"response": payload},
        )

    body: dict[str, Any] = payload["responseBody"]
    token: str = body["accessToken"]
    expires_in: int = int(body.get("expiresIn", 1800))

    _cached_token = token
    _token_expires_at = now + timedelta(
        seconds=max(expires_in - _TOKEN_EXPIRY_BUFFER_SECONDS, 30)
    )

    logger.info("Monnify token acquired (expires in %ds)", expires_in)
    return token


# ---------- Public API ----------

async def list_banks() -> list[dict[str, Any]]:
    """Return the list of Nigerian banks supported by Monnify."""
    _assert_configured()
    token: str = await _get_access_token()

    async with httpx.AsyncClient(
        base_url=settings.MONNIFY_BASE_URL,
        timeout=settings.MONNIFY_TIMEOUT_SECONDS,
    ) as client:
        response = await client.get(
            _BANKS_PATH,
            headers={"Authorization": f"Bearer {token}"},
        )

    if response.status_code != 200:
        raise MonnifyError(
            "Failed to fetch bank list from Monnify.",
            context={"status": response.status_code, "body": response.text[:500]},
        )

    payload: dict[str, Any] = response.json()
    if not payload.get("requestSuccessful"):
        raise MonnifyError("Monnify bank list request failed.", context={"response": payload})

    return payload["responseBody"]


async def verify_account_name(
    *,
    account_number: str,
    bank_code: str,
) -> str:
    """
    Verify a bank account and return the registered account name.

    Uses the free Name Enquiry endpoint (available in sandbox and live).
    """
    _assert_configured()
    token: str = await _get_access_token()

    async with httpx.AsyncClient(
        base_url=settings.MONNIFY_BASE_URL,
        timeout=settings.MONNIFY_TIMEOUT_SECONDS,
    ) as client:
        response = await client.get(
            _VALIDATE_ACCOUNT_PATH,
            params={"accountNumber": account_number, "bankCode": bank_code},
            headers={"Authorization": f"Bearer {token}"},
        )

    if response.status_code != 200:
        raise MonnifyError(
            "Failed to verify bank account.",
            context={"status": response.status_code, "body": response.text[:500]},
        )

    payload: dict[str, Any] = response.json()
    if not payload.get("requestSuccessful"):
        raise MonnifyError(
            "Monnify account verification failed.",
            context={"response": payload},
        )

    return payload["responseBody"]["accountName"]


async def create_reserved_account(
    *,
    account_reference: str,
    customer_name: str,
    customer_email: str,
    customer_bvn: str | None = None,
    customer_nin: str | None = None,
) -> dict[str, Any]:
    """
    Create a Monnify reserved (permanent virtual) account.

    BVN or NIN is mandatory for compliance.
    """
    _assert_configured()

    if not customer_bvn and not customer_nin:
        raise MonnifyError(
            "BVN or NIN is required to create a reserved account.",
            context={"account_reference": account_reference},
        )

    token: str = await _get_access_token()

    payload: dict[str, Any] = {
        "accountReference": account_reference,
        "accountName": customer_name,
        "currencyCode": "NGN",
        "contractCode": settings.MONNIFY_CONTRACT_CODE,
        "customerEmail": customer_email,
        "customerName": customer_name,
        "getAllAvailableBanks": False,
    }
    if customer_bvn:
        payload["bvn"] = customer_bvn
    if customer_nin:
        payload["nin"] = customer_nin

    async with httpx.AsyncClient(
        base_url=settings.MONNIFY_BASE_URL,
        timeout=settings.MONNIFY_TIMEOUT_SECONDS,
    ) as client:
        response = await client.post(
            _RESERVED_ACCOUNT_PATH,
            json=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
        )

    if response.status_code not in (200, 201):
        raise MonnifyError(
            "Failed to create reserved account.",
            context={
                "status": response.status_code,
                "body": response.text[:500],
                "reference": account_reference,
            },
        )

    body: dict[str, Any] = response.json()
    if not body.get("requestSuccessful"):
        raise MonnifyError(
            "Monnify rejected reserved account creation.",
            context={"response": body, "reference": account_reference},
        )

    return body["responseBody"]


async def initiate_transfer(
    *,
    amount: Decimal,
    reference: str,
    narration: str,
    destination_bank_code: str,
    destination_account_number: str,
    destination_account_name: str,
) -> dict[str, Any]:
    """
    Initiate a single transfer to a rider's bank account.

    destinationAccountName is mandatory as of April 2026.
    If MFA is enabled, response status will be PENDING_AUTHORIZATION.
    """
    _assert_configured()
    token: str = await _get_access_token()

    payload: dict[str, Any] = {
        "amount": str(amount),
        "reference": reference,
        "narration": narration,
        "destinationBankCode": destination_bank_code,
        "destinationAccountNumber": destination_account_number,
        "destinationAccountName": destination_account_name,
        "currency": "NGN",
        "sourceAccountNumber": settings.MONNIFY_WALLET_ACCOUNT_NUMBER,
    }

    async with httpx.AsyncClient(
        base_url=settings.MONNIFY_BASE_URL,
        timeout=settings.MONNIFY_TIMEOUT_SECONDS,
    ) as client:
        response = await client.post(
            _SINGLE_TRANSFER_PATH,
            json=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
        )

    if response.status_code not in (200, 201):
        raise MonnifyError(
            "Monnify transfer initiation failed.",
            context={
                "status": response.status_code,
                "body": response.text[:500],
                "reference": reference,
            },
        )

    body: dict[str, Any] = response.json()
    if not body.get("requestSuccessful"):
        raise MonnifyError(
            "Monnify transfer request was rejected.",
            context={"response": body, "reference": reference},
        )

    response_body: dict[str, Any] = body["responseBody"]

    # Detect MFA pending state
    if response_body.get("status") == "PENDING_AUTHORIZATION":
        raise MonnifyMFAPendingError(
            reference=reference,
            provider_reference=response_body.get("reference", reference),
        )

    return response_body


async def authorize_transfer_otp(
    *,
    reference: str,
    otp: str,
) -> dict[str, Any]:
    """
    Submit an OTP to authorize a transfer that returned PENDING_AUTHORIZATION.

    The OTP is emailed to the Monnify account's registered email address.
    """
    _assert_configured()
    token: str = await _get_access_token()

    payload: dict[str, Any] = {"reference": reference, "otp": otp}

    async with httpx.AsyncClient(
        base_url=settings.MONNIFY_BASE_URL,
        timeout=settings.MONNIFY_TIMEOUT_SECONDS,
    ) as client:
        response = await client.post(
            _AUTHORIZE_TRANSFER_PATH,
            json=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
        )

    if response.status_code not in (200, 201):
        raise MonnifyError(
            "Failed to authorize transfer with OTP.",
            context={"status": response.status_code, "body": response.text[:500]},
        )

    body: dict[str, Any] = response.json()
    if not body.get("requestSuccessful"):
        raise MonnifyError(
            "OTP authorization was rejected.",
            context={"response": body, "reference": reference},
        )

    return body["responseBody"]


def verify_webhook_signature(
    raw_body: bytes,
    signature_header: str,
) -> bool:
    """
    Verify a Monnify webhook signature.

    IMPORTANT: The monnify-signature header is only present on
    production webhooks. Sandbox notifications do not include it.

    If running in SANDBOX mode and the header is missing, we allow the
    request through (for testing). In production, a missing header
    always fails verification.
    """
    if not signature_header:
        # Sandbox has no signature header — allow through for testing.
        if settings.MONNIFY_ENV == "SANDBOX":
            logger.warning(
                "Sandbox webhook without signature — allowing through."
            )
            return True
        logger.error("Production webhook missing signature header.")
        return False

    secret: str = settings.MONNIFY_WEBHOOK_SECRET or settings.MONNIFY_SECRET_KEY
    if not secret:
        return False

    computed: str = hmac.new(
        secret.encode("utf-8"),
        raw_body,
        hashlib.sha512,
    ).hexdigest()
    return hmac.compare_digest(computed, signature_header)




# """
# Monnify API client.

# Handles:
#     - OAuth token acquisition (cached until expiry).
#     - Bank account name verification.
#     - Bank list lookup.
#     - Single transfer initiation (disbursement).

# All HTTP calls use httpx.AsyncClient with a bounded timeout. Tokens
# are cached in memory keyed by expiry, so back-to-back calls do not
# re-authenticate.
# """

# import base64
# from datetime import datetime, timedelta, timezone
# from decimal import Decimal
# from typing import Any, Final

# import httpx
# import hashlib
# import hmac

# from app.config import get_settings
# from app.core.exceptions import ExternalServiceError

# settings = get_settings()

# # ---------- Constants ----------

# _TOKEN_PATH: Final[str] = "/api/v1/auth/login"
# _BANKS_PATH: Final[str] = "/api/v1/banks"
# _VALIDATE_ACCOUNT_PATH: Final[str] = "/api/v1/disbursements/account/validate"
# _SINGLE_TRANSFER_PATH: Final[str] = "/api/v1/disbursements/single"
# _RESERVED_ACCOUNT_PATH: Final[str] = "/api/v2/bank-transfer/reserved-accounts"

# # Refresh the token 60s before it actually expires to avoid racing.
# _TOKEN_EXPIRY_BUFFER_SECONDS: Final[int] = 60

# # In-memory token cache. Resets on process restart, which is fine.
# _cached_token: str | None = None
# _token_expires_at: datetime | None = None


# # ---------- Errors ----------

# class MonnifyError(ExternalServiceError):
#     """Raised when the Monnify API returns an error."""

#     code: str = "monnify_error"

#     def __init__(self, message: str, context: dict[str, Any] | None = None) -> None:
#         super().__init__(message=message, context=context or {})


# # ---------- Helpers ----------

# def _auth_header() -> str:
#     """Build the HTTP Basic auth header for Monnify."""
#     raw: bytes = f"{settings.MONNIFY_API_KEY}:{settings.MONNIFY_SECRET_KEY}".encode(
#         "utf-8"
#     )
#     return "Basic " + base64.b64encode(raw).decode("utf-8")


# def _is_configured() -> bool:
#     """Return True if Monnify credentials are set."""
#     return all(
#         [
#             settings.MONNIFY_API_KEY,
#             settings.MONNIFY_SECRET_KEY,
#             settings.MONNIFY_CONTRACT_CODE,
#         ]
#     )


# def _assert_configured() -> None:
#     if not _is_configured():
#         raise MonnifyError(
#             "Monnify credentials are not configured.",
#             context={"monnify_env": settings.MONNIFY_ENV},
#         )


# async def _get_access_token() -> str:
#     """
#     Fetch (or return cached) Monnify access token.

#     Tokens are valid for ~1 hour; we refresh at 60s before expiry.
#     """
#     global _cached_token, _token_expires_at

#     now: datetime = datetime.now(timezone.utc)
#     if _cached_token and _token_expires_at and _token_expires_at > now:
#         return _cached_token

#     async with httpx.AsyncClient(
#         base_url=settings.MONNIFY_BASE_URL,
#         timeout=settings.MONNIFY_TIMEOUT_SECONDS,
#     ) as client:
#         response = await client.post(
#             _TOKEN_PATH,
#             headers={"Authorization": _auth_header()},
#         )

#     if response.status_code != 200:
#         raise MonnifyError(
#             "Failed to authenticate with Monnify.",
#             context={
#                 "status": response.status_code,
#                 "body": response.text[:500],
#             },
#         )

#     payload: dict[str, Any] = response.json()
#     if not payload.get("requestSuccessful"):
#         raise MonnifyError(
#             "Monnify auth request was not successful.",
#             context={"response": payload},
#         )

#     body: dict[str, Any] = payload["responseBody"]
#     token: str = body["accessToken"]
#     expires_in: int = int(body.get("expiresIn", 3600))

#     _cached_token = token
#     _token_expires_at = now + timedelta(
#         seconds=max(expires_in - _TOKEN_EXPIRY_BUFFER_SECONDS, 30)
#     )
#     return token


# # ---------- Public API ----------

# async def list_banks() -> list[dict[str, Any]]:
#     """
#     Return the list of Nigerian banks supported by Monnify.

#     Each entry typically contains `name` and `code`.
#     """
#     _assert_configured()
#     token: str = await _get_access_token()

#     async with httpx.AsyncClient(
#         base_url=settings.MONNIFY_BASE_URL,
#         timeout=settings.MONNIFY_TIMEOUT_SECONDS,
#     ) as client:
#         response = await client.get(
#             _BANKS_PATH,
#             headers={"Authorization": f"Bearer {token}"},
#         )

#     if response.status_code != 200:
#         raise MonnifyError(
#             "Failed to fetch bank list from Monnify.",
#             context={"status": response.status_code, "body": response.text[:500]},
#         )

#     payload: dict[str, Any] = response.json()
#     if not payload.get("requestSuccessful"):
#         raise MonnifyError("Monnify bank list request failed.", context={"response": payload})

#     return payload["responseBody"]


# async def verify_account_name(
#     *,
#     account_number: str,
#     bank_code: str,
# ) -> str:
#     """
#     Verify a bank account and return the registered account name.

#     Raises:
#         MonnifyError: If the account cannot be resolved or credentials are missing.
#     """
#     _assert_configured()
#     token: str = await _get_access_token()

#     async with httpx.AsyncClient(
#         base_url=settings.MONNIFY_BASE_URL,
#         timeout=settings.MONNIFY_TIMEOUT_SECONDS,
#     ) as client:
#         response = await client.get(
#             _VALIDATE_ACCOUNT_PATH,
#             params={"accountNumber": account_number, "bankCode": bank_code},
#             headers={"Authorization": f"Bearer {token}"},
#         )

#     if response.status_code != 200:
#         raise MonnifyError(
#             "Failed to verify bank account.",
#             context={"status": response.status_code, "body": response.text[:500]},
#         )

#     payload: dict[str, Any] = response.json()
#     if not payload.get("requestSuccessful"):
#         raise MonnifyError(
#             "Monnify account verification failed.",
#             context={"response": payload},
#         )

#     return payload["responseBody"]["accountName"]


# async def initiate_transfer(
#     *,
#     amount: Decimal,
#     reference: str,
#     narration: str,
#     destination_bank_code: str,
#     destination_account_number: str,
#     destination_account_name: str,
# ) -> dict[str, Any]:
#     """
#     Initiate a single transfer to a rider's bank account.

#     Returns the raw Monnify response body (contains the transaction reference
#     we persist for webhook reconciliation).

#     Raises:
#         MonnifyError: On any non-2xx response or failed request.
#     """
#     _assert_configured()
#     token: str = await _get_access_token()

#     payload: dict[str, Any] = {
#         "amount": str(amount),
#         "reference": reference,
#         "narration": narration,
#         "destinationBankCode": destination_bank_code,
#         "destinationAccountNumber": destination_account_number,
#         "destinationAccountName": destination_account_name,
#         "currency": "NGN",
#         "sourceAccountNumber": settings.MONNIFY_WALLET_ACCOUNT_NUMBER,
#     }

#     async with httpx.AsyncClient(
#         base_url=settings.MONNIFY_BASE_URL,
#         timeout=settings.MONNIFY_TIMEOUT_SECONDS,
#     ) as client:
#         response = await client.post(
#             _SINGLE_TRANSFER_PATH,
#             json=payload,
#             headers={
#                 "Authorization": f"Bearer {token}",
#                 "Content-Type": "application/json",
#             },
#         )

#     if response.status_code not in (200, 201):
#         raise MonnifyError(
#             "Monnify transfer initiation failed.",
#             context={
#                 "status": response.status_code,
#                 "body": response.text[:500],
#                 "reference": reference,
#             },
#         )

#     body: dict[str, Any] = response.json()
#     if not body.get("requestSuccessful"):
#         raise MonnifyError(
#             "Monnify transfer request was rejected.",
#             context={"response": body, "reference": reference},
#         )

#     return body["responseBody"]


# def verify_webhook_signature(
#     raw_body: bytes,
#     signature_header: str,
# ) -> bool:
#     """
#     Verify a Monnify webhook signature.

#     Monnify computes an HMAC-SHA512 of the raw request body using the
#     client secret key and sends it as the `monnify-signature` header.
#     The check must be constant-time to avoid timing attacks.

#     Args:
#         raw_body: The exact bytes received in the request body.
#         signature_header: The value of the `monnify-signature` header.

#     Returns:
#         True if the signature matches; False otherwise.
#     """
#     secret: str = settings.MONNIFY_WEBHOOK_SECRET or settings.MONNIFY_SECRET_KEY
#     if not secret:
#         return False
#     computed: str = hmac.new(
#         secret.encode("utf-8"),
#         raw_body,
#         hashlib.sha512,
#     ).hexdigest()
#     return hmac.compare_digest(computed, signature_header)


# async def create_reserved_account(
#     *,
#     account_reference: str,
#     customer_name: str,
#     customer_email: str,
# ) -> dict[str, Any]:
#     """
#     Create a Monnify reserved (permanent virtual) account for a customer.

#     Returns the raw responseBody — typically contains `accounts` (a list
#     of {bankCode, bankName, accountNumber, accountName}).
#     """
#     _assert_configured()
#     token: str = await _get_access_token()

#     payload: dict[str, Any] = {
#         "accountReference": account_reference,
#         "accountName": customer_name,
#         "currencyCode": "NGN",
#         "contractCode": settings.MONNIFY_CONTRACT_CODE,
#         "customerEmail": customer_email,
#         "customerName": customer_name,
#         "getAllAvailableBanks": False,
#     }

#     async with httpx.AsyncClient(
#         base_url=settings.MONNIFY_BASE_URL,
#         timeout=settings.MONNIFY_TIMEOUT_SECONDS,
#     ) as client:
#         response = await client.post(
#             _RESERVED_ACCOUNT_PATH,
#             json=payload,
#             headers={
#                 "Authorization": f"Bearer {token}",
#                 "Content-Type": "application/json",
#             },
#         )

#     if response.status_code not in (200, 201):
#         raise MonnifyError(
#             "Failed to create reserved account.",
#             context={
#                 "status": response.status_code,
#                 "body": response.text[:500],
#                 "reference": account_reference,
#             },
#         )

#     body: dict[str, Any] = response.json()
#     if not body.get("requestSuccessful"):
#         raise MonnifyError(
#             "Monnify rejected reserved account creation.",
#             context={"response": body, "reference": account_reference},
#         )

#     return body["responseBody"]