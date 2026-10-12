"""
Webhook routes.

Prefix: /webhooks (no API version prefix — external systems expect
stable paths).

    POST /webhooks/monnify    receive events from Monnify

Signature verification is mandatory. Unverified payloads receive 401.
"""

import json
import logging
from typing import Any

from fastapi import APIRouter, Depends, Header, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services import monnify_service, webhook_service

logger = logging.getLogger(__name__)

router: APIRouter = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post(
    "/monnify",
    status_code=status.HTTP_200_OK,
    summary="Receive Monnify webhook events.",
)
async def monnify_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
    monnify_signature: str = Header(default="", alias="monnify-signature"),
) -> JSONResponse:
    """
    Handle a Monnify webhook.

    Always returns 200 on signature-valid payloads (even if we ignore
    the event) so Monnify stops retrying. Returns 401 on bad signatures.
    Returns 400 on malformed JSON.
    """
    raw_body: bytes = await request.body()

    if not monnify_service.verify_webhook_signature(
        raw_body=raw_body,
        signature_header=monnify_signature,
    ):
        logger.warning("Monnify webhook signature verification failed.")
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"error": "invalid_signature"},
        )

    try:
        payload: dict[str, Any] = json.loads(raw_body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        logger.warning("Monnify webhook body was not valid JSON.")
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error": "invalid_json"},
        )

    event_type: str = payload.get("eventType", "")
    event_data: dict[str, Any] = payload.get("eventData", {})

    try:
        await webhook_service.handle_event(db, event_type, event_data)
        await db.commit()
    except Exception:
        await db.rollback()
        logger.exception(
            "Error handling Monnify webhook eventType=%s", event_type
        )
        # Return 500 so Monnify retries.
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"error": "processing_failed"},
        )

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"status": "received"},
    )