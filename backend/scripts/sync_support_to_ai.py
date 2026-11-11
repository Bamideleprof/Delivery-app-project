# backend/scripts/sync_support_to_ai.py
import asyncio
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models.support_ticket import SupportTicket
from app.models.support_message import SupportMessage
from app.rag.embedder import embed_text
from app.rag.vector_store import collection  # Ensure this is your ChromaDB collection

async def sync_past_support():
    print("🚀 Starting sync of past human support to AI...")
    
    async with AsyncSessionLocal() as db:
        # 1. Fetch all RESOLVED tickets
        result = await db.execute(
            select(SupportTicket).where(SupportTicket.status == 'resolved')
        )
        tickets = result.scalars().all()
        
        if not tickets:
            print("No resolved tickets found to learn from.")
            return

        total_learned = 0
        for ticket in tickets:
            # 2. Fetch messages for this ticket
            msg_result = await db.execute(
                select(SupportMessage)
                .where(SupportMessage.ticket_id == ticket.id)
                .order_by(SupportMessage.created_at.asc())
            )
            messages = msg_result.scalars().all()
            
            # 3. Combine Q&A into a single context block
            # (e.g., "User asked X. Admin replied Y.")
            conversation_text = ""
            for msg in messages:
                role = "User" if msg.sender == "user" else "Admin"
                conversation_text += f"{role}: {msg.content}\n"
            
            if not conversation_text.strip():
                continue
                
            # 4. Format as a knowledge chunk
            knowledge_chunk = f"Problem: {ticket.question}\nResolution:\n{conversation_text}"
            
            # 5. Embed and save to ChromaDB
            try:
                vector = await embed_text(knowledge_chunk)
                
                collection.add(
                    documents=[knowledge_chunk],
                    embeddings=[vector],
                    metadatas=[{"source": "human_support", "ticket_id": str(ticket.id)}],
                    ids=[f"support_ticket_{ticket.id}"]
                )
                total_learned += 1
            except Exception as e:
                print(f"❌ Failed to embed ticket {ticket.id}: {e}")
                
        print(f"✅ Successfully trained AI on {total_learned} human support conversations!")

if __name__ == "__main__":
    asyncio.run(sync_past_support())