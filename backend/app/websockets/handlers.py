"""
WebSocket endpoint for order chat.

Path: /ws/orders/{order_id}?token=<JWT>

The token is passed as a query parameter because browsers cannot set
custom headers on WebSocket upgrades. On connect:

    1. Decode + validate the JWT.
    2. Load the order and verify the user is a party to it.
    3. Register the socket in the order's room.
    4. Push recent history so the client has context.
    5. Forward incoming messages to the REST layer for persistence.

Incoming JSON frames:
    { "content": "...", "message_type": "text" | "image", "attachment_url": "..." }

Outgoing JSON frames:
    { "event": "message", "data": <MessageRead> }
    { "event": "system", "data": <MessageRead> }
    { "event": "error", "data": { "message": "..." } }
"""

import logging
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError  # type: ignore[import-untyped]
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.database import AsyncSessionLocal
from app.models.message import Message, MessageType
from app.models.order import Order
from app.models.user import User, UserRole
from app.schemas.message import MessageRead
from app.services import chat_service
from app.services.auth_service import get_user_by_id
from app.websockets.manager import manager
from app.models.support_message import SupportMessage
from app.models.support_ticket import SupportTicket

logger = logging.getLogger(__name__)


async def _load_order(db: AsyncSession, order_id: str) -> Order | None:
    stmt = select(Order).where(Order.id == order_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def _resolve_user(db: AsyncSession, token: str) -> User | None:
    try:
        payload: dict[str, Any] = decode_token(token)
    except (ExpiredSignatureError, InvalidTokenError):
        return None
    user_id = payload.get("sub")
    if not isinstance(user_id, str) or not user_id:
        return None
    return await get_user_by_id(db, user_id)


def _is_party(order: Order, user: User) -> bool:
    if user.role == UserRole.ADMIN:
        return True
    return user.id in (order.buyer_id, order.rider_id)


async def order_chat_websocket(
    websocket: WebSocket,
    order_id: str,
    token: str,
) -> None:
    """WebSocket endpoint handler for /ws/orders/{order_id}."""

    await websocket.accept()

    async with AsyncSessionLocal() as db:
        user = await _resolve_user(db, token)
        if user is None:
            await websocket.send_json(
                {"event": "error", "data": {"message": "Invalid or missing token."}}
            )
            await websocket.close(code=4401)
            return

        order = await _load_order(db, order_id)
        if order is None:
            await websocket.send_json(
                {"event": "error", "data": {"message": "Order not found."}}
            )
            await websocket.close(code=4404)
            return

        if not _is_party(order, user):
            await websocket.send_json(
                {
                    "event": "error",
                    "data": {"message": "Not a participant in this order."},
                }
            )
            await websocket.close(code=4403)
            return

        # Register in the room.
        await manager.join(order_id, websocket)

        # Push recent history (last 50 messages).
        try:
            history, _ = await chat_service.list_messages(
                db, order=order, user=user, limit=50, offset=0
            )
            for msg in history:
                await websocket.send_json(
                    {
                        "event": "history",
                        "data": MessageRead.model_validate(msg).model_dump(
                            mode="json"
                        ),
                    }
                )
        except Exception:
            logger.exception("Failed to push chat history for order %s", order_id)

    try:
        while True:
            data: dict[str, Any] = await websocket.receive_json()
            await _handle_incoming(order_id=order_id, user_id=user.id, data=data)
    except WebSocketDisconnect:
        logger.info("WS disconnect order=%s user=%s", order_id, user.id)
    except Exception:
        logger.exception("WS error order=%s user=%s", order_id, user.id)
    finally:
        await manager.leave(order_id, websocket)


async def _handle_incoming(
    *,
    order_id: str,
    user_id: str,
    data: dict[str, Any],
) -> None:
    """
    Persist an incoming frame and broadcast the resulting message.

    Uses its own DB session because WebSocket lifetime exceeds a
    single request cycle.
    """
    content: str = str(data.get("content", "")).strip()
    if not content:
        return

    message_type_raw: str = str(data.get("message_type", "text"))
    try:
        message_type: MessageType = MessageType(message_type_raw)
    except ValueError:
        message_type = MessageType.TEXT

    if message_type == MessageType.SYSTEM:
        message_type = MessageType.TEXT  # silently reject system via WS

    attachment_url = data.get("attachment_url")

    async with AsyncSessionLocal() as db:
        order = await _load_order(db, order_id)
        if order is None:
            return
        sender = await get_user_by_id(db, user_id)
        if sender is None:
            return
        if not _is_party(order, sender):
            return

        try:
            message: Message = await chat_service.create_message(
                db,
                order=order,
                sender=sender,
                content=content,
                message_type=message_type,
                attachment_url=attachment_url,
            )
        except Exception:
            logger.exception("Failed to persist WS message")
            return

    payload = MessageRead.model_validate(message).model_dump(mode="json")
    await manager.broadcast(
        order_id,
        {"event": "message", "data": payload},
    )
    
async def support_chat_websocket(websocket: WebSocket, session_id: str) -> None:
    await websocket.accept()
    await manager.join(f"support_{session_id}", websocket)
    
    try:
        while True:
            data = await websocket.receive_json()
            
            # Save the message to the database so the Admin doesn't miss it
            async with AsyncSessionLocal() as db:
                ticket = (await db.execute(select(SupportTicket).where(SupportTicket.session_id == session_id))).scalar_one_or_none()
                
                if ticket:
                    msg = SupportMessage(
                        ticket_id=ticket.id,
                        sender=data.get("sender", "user"),
                        content=data.get("content", "")
                    )
                    db.add(msg)
                    await db.commit()

            # Broadcast to everyone in the room
            await manager.broadcast(
                f"support_{session_id}",
                {"event": "message", "data": data}
            )
    except WebSocketDisconnect:
        await manager.leave(f"support_{session_id}", websocket)