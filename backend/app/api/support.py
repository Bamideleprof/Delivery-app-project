from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from datetime import datetime
# ✅ Ensure you are importing require_admin
from app.api.deps import require_admin 
from app.database import get_db
from app.models.user import User
from app.models.support_ticket import SupportTicket
from app.models.support_message import SupportMessage
from app.rag.chatbot import answer_question
from app.schemas.support import SupportAskRequest, SupportAskResponse, SupportSource
from app.websockets.manager import manager

router: APIRouter = APIRouter(prefix="/support", tags=["support"])

class MessageRequest(BaseModel):
    content: str
    sender: str

@router.post("/ask", response_model=SupportAskResponse)
async def ask_endpoint(
    payload: SupportAskRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SupportAskResponse:
    
    # Check if this user already has an open ticket
    existing_ticket = (await db.execute(
        select(SupportTicket)
        .where(SupportTicket.session_id == payload.session_id, SupportTicket.status == "pending")
    )).scalars().first()

    if payload.force_escalation:
        if not existing_ticket:
            ticket = SupportTicket(question="User requested human agent", session_id=payload.session_id, role=payload.role)
            db.add(ticket)
            await db.commit()
            
        return SupportAskResponse(answer="I have connected you to a human agent. Please type your message below.", escalated=True, sources=[])

    result = await answer_question(payload.question)
    
    if result["escalated"] and not existing_ticket:
        ticket = SupportTicket(question=payload.question, session_id=payload.session_id)
        db.add(ticket)
        await db.commit()

    return SupportAskResponse(answer=result["answer"], escalated=result["escalated"], sources=[SupportSource(**s) for s in result["sources"]],action=result.get("action")) # ✅ Passes the action button)

@router.get("/tickets/by-session/{session_id}/messages")
async def get_session_messages(session_id: str, db: Annotated[AsyncSession, Depends(get_db)]):
    ticket = (await db.execute(
        select(SupportTicket)
        .where(SupportTicket.session_id == session_id)
        .order_by(SupportTicket.created_at.desc())
    )).scalars().first()
    
    if not ticket: return []
    
    stmt = select(SupportMessage).where(SupportMessage.ticket_id == ticket.id).order_by(SupportMessage.created_at.asc())
    result = await db.execute(stmt)
    return result.scalars().all()

@router.post("/tickets/by-session/{session_id}/messages")
async def send_user_message(session_id: str, payload: MessageRequest, db: Annotated[AsyncSession, Depends(get_db)]):
    ticket = (await db.execute(
        select(SupportTicket)
        .where(SupportTicket.session_id == session_id)
        .order_by(SupportTicket.created_at.desc())
    )).scalars().first()
    
    if not ticket:
        raise HTTPException(status_code=404, detail="No active support ticket found.")
    
    msg = SupportMessage(ticket_id=ticket.id, sender=payload.sender, content=payload.content)
    db.add(msg)
    await db.commit()
    await manager.broadcast(f"support_{session_id}", {"event": "message", "data": payload.model_dump()})
    return {"status": "success"}

@router.get("/tickets")
async def get_tickets(
    _admin: Annotated[User, Depends(require_admin)], 
    db: Annotated[AsyncSession, Depends(get_db)]
):
    stmt = select(SupportTicket).where(SupportTicket.status == "pending").order_by(SupportTicket.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()

# ✅ NEW ENDPOINT FIX
@router.get("/tickets/history")
async def get_resolved_tickets(
    _admin: Annotated[User, Depends(require_admin)], # ✅ Fixed: use require_admin
    db: Annotated[AsyncSession, Depends(get_db)]
):
    # Fetch tickets where status is NOT 'pending' (i.e. resolved)
    stmt = select(SupportTicket).where(SupportTicket.status != "pending").order_by(SupportTicket.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()

@router.patch("/tickets/{ticket_id}/resolve")
async def resolve_ticket(
    ticket_id: str, 
    _admin: Annotated[User, Depends(require_admin)], 
    db: Annotated[AsyncSession, Depends(get_db)]
):
    ticket = (await db.execute(select(SupportTicket).where(SupportTicket.id == ticket_id))).scalar_one_or_none()
    if ticket:
        ticket.status = "resolved"
        await db.commit()
    return {"status": "success"}

@router.get("/tickets/{ticket_id}/messages")
async def get_ticket_messages(
    ticket_id: str, 
    _admin: Annotated[User, Depends(require_admin)], 
    db: Annotated[AsyncSession, Depends(get_db)]
):
    stmt = select(SupportMessage).where(SupportMessage.ticket_id == ticket_id).order_by(SupportMessage.created_at.asc())
    result = await db.execute(stmt)
    return result.scalars().all()

@router.post("/tickets/{ticket_id}/messages")
async def send_admin_message(
    ticket_id: str, 
    payload: MessageRequest, 
    _admin: Annotated[User, Depends(require_admin)], 
    db: Annotated[AsyncSession, Depends(get_db)]
):
    ticket = (await db.execute(select(SupportTicket).where(SupportTicket.id == ticket_id))).scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    
    msg = SupportMessage(ticket_id=ticket.id, sender=payload.sender, content=payload.content)
    db.add(msg)
    await db.commit()
    await manager.broadcast(f"support_{ticket.session_id}", {"event": "message", "data": payload.model_dump()})
    return {"status": "success"}


@router.patch("/tickets/by-session/{session_id}/read")
async def mark_session_messages_read(session_id: str, db: Annotated[AsyncSession, Depends(get_db)]):
    # 1. Find the ticket
    ticket = (await db.execute(
        select(SupportTicket)
        .where(SupportTicket.session_id == session_id)
        .order_by(SupportTicket.created_at.desc())
    )).scalars().first()
    
    if not ticket:
        return {"status": "no ticket"}

    # 2. Update all unread 'user' messages in this ticket
    stmt = select(SupportMessage).where(
        SupportMessage.ticket_id == ticket.id,
        SupportMessage.sender == 'user',
        SupportMessage.read_at.is_(None)
    )
    messages = (await db.execute(stmt)).scalars().all()
    
    if messages:
        now = datetime.utcnow()
        for msg in messages:
            msg.read_at = now
        await db.commit()
        
        # 3. Broadcast to the user that admin read their messages
        await manager.broadcast(f"support_{session_id}", {"event": "messages_read"})
        
    return {"status": "success"}