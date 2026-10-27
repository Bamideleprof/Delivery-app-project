"""
Chat REST routes.

Prefix: /{API_VERSION}/chat

    GET  /chat/orders/{order_id}/messages    paginated history
    POST /chat/orders/{order_id}/messages    send a message
    POST /chat/orders/{order_id}/read        mark all as read
    GET  /chat/orders/{order_id}/unread      unread count

Live delivery uses the WebSocket at /ws/orders/{order_id}. REST is for
pagination, backfill, and clients that don't use WebSocket.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models.message import Message
from app.models.order import Order
from app.models.user import User
from app.schemas.message import (
    MessageListResponse,
    MessageRead,
    SendMessageRequest,
    UnreadCountResponse,
)
from app.services import chat_service, order_service

router: APIRouter = APIRouter(prefix="/chat", tags=["chat"])


@router.get(
    "/orders/{order_id}/messages",
    response_model=MessageListResponse,
    summary="List chat messages for an order (newest page, oldest-first within the page).",
)
async def list_messages_endpoint(
    order_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> MessageListResponse:
    order: Order = await order_service.get_order_for_user(db, user, order_id)
    messages, total = await chat_service.list_messages(
        db, order=order, user=user, limit=limit, offset=offset
    )
    return MessageListResponse(
        items=[MessageRead.model_validate(m) for m in messages],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/orders/{order_id}/messages",
    response_model=MessageRead,
    status_code=status.HTTP_201_CREATED,
    summary="Send a message on an order thread.",
)
async def send_message_endpoint(
    order_id: str,
    payload: SendMessageRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageRead:
    order: Order = await order_service.get_order_for_user(db, user, order_id)
    message: Message = await chat_service.create_message(
        db,
        order=order,
        sender=user,
        content=payload.content,
        message_type=payload.message_type,
        attachment_url=payload.attachment_url,
    )

    # Push to any live WebSocket clients on this order.
    from app.websockets.manager import manager

    await manager.broadcast(
        order.id,
        {
            "event": "message",
            "data": MessageRead.model_validate(message).model_dump(mode="json"),
        },
    )

    return MessageRead.model_validate(message)


@router.post(
    "/orders/{order_id}/read",
    response_model=UnreadCountResponse,
    summary="Mark all unread messages from the other party as read.",
)
async def mark_read_endpoint(
    order_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UnreadCountResponse:
    order: Order = await order_service.get_order_for_user(db, user, order_id)
    
    # 1. Mark as read in the database
    updated_count = await chat_service.mark_messages_read(db, order=order, user=user)
    
    # 2. If we actually updated something, broadcast it via WebSocket
    if updated_count > 0:
        from app.websockets.manager import manager
        await manager.broadcast(
            order.id,
            {
                "event": "messages_read",
                "data": {"reader_id": user.id}
            }
        )
        
    return UnreadCountResponse(order_id=order.id, unread_count=0)

@router.get(
    "/orders/{order_id}/unread",
    response_model=UnreadCountResponse,
    summary="Count unread messages in this order thread.",
)
async def unread_count_endpoint(
    order_id: str,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UnreadCountResponse:
    order: Order = await order_service.get_order_for_user(db, user, order_id)
    count: int = await chat_service.unread_count(db, order=order, user=user)
    return UnreadCountResponse(order_id=order.id, unread_count=count)