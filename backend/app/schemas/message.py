"""
Pydantic schemas for order chat.

Request schemas:
    - SendMessageRequest : payload for POST /chat/orders/{id}/messages

Response schemas:
    - MessageRead        : one message as returned to the API

WebSocket messages use the same `MessageRead` shape so clients have
one decoder.
"""

from datetime import datetime
from typing import Final

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.message import MessageType

# ---------- Constants ----------

_MAX_CONTENT_LENGTH: Final[int] = 2000
_MAX_URL_LENGTH: Final[int] = 500


# ---------- Requests ----------

class SendMessageRequest(BaseModel):
    """
    Payload for POST /chat/orders/{order_id}/messages.

    `message_type` is chosen by the client. The backend does not accept
    `system` type here — system messages are created by the platform
    only (e.g. on order state changes).
    """

    content: str = Field(..., min_length=1, max_length=_MAX_CONTENT_LENGTH)
    message_type: MessageType = Field(default=MessageType.TEXT)
    attachment_url: str | None = Field(default=None, max_length=_MAX_URL_LENGTH)

    @field_validator("message_type")
    @classmethod
    def disallow_system(cls, value: MessageType) -> MessageType:
        if value == MessageType.SYSTEM:
            raise ValueError("Cannot send system messages via this endpoint.")
        return value

    @field_validator("attachment_url")
    @classmethod
    def attachment_required_for_image(
        cls, value: str | None, info
    ) -> str | None:
        message_type: MessageType | None = info.data.get("message_type")
        if message_type == MessageType.IMAGE and not value:
            raise ValueError(
                "attachment_url is required when message_type is 'image'."
            )
        return value


# ---------- Responses ----------

class MessageRead(BaseModel):
    """One message as returned to the API or pushed over WebSocket."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    order_id: str
    sender_id: str
    message_type: MessageType
    content: str
    attachment_url: str | None
    read_at: datetime | None
    created_at: datetime


class MessageListResponse(BaseModel):
    """Paginated message history for one order."""

    items: list[MessageRead]
    total: int
    limit: int
    offset: int


class UnreadCountResponse(BaseModel):
    """Response for GET /chat/orders/{order_id}/unread."""

    order_id: str
    unread_count: int