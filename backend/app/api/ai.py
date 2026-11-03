import json
import logging
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status, Request
from google import genai
from google.genai import types
from pydantic import BaseModel

from app.api.deps import get_current_user, require_admin
from app.config import get_settings
from app.models.user import User
from app.models.order import ItemSize, Order
from app.models.message import Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from typing import Annotated
from app.core.limiter import limiter

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/ai", tags=["ai"])

# Initialize the Gemini client
client = genai.Client(api_key=settings.GEMINI_API_KEY)

# --- SCHEMAS ---
class PriceSuggestionRequest(BaseModel):
    pickup_address: str
    dropoff_address: str
    item_size: ItemSize
    
# --- ROUTES ---
@router.post("/parse-address")
@limiter.limit("5/minute")
async def parse_address_from_image(
    request: Request,
    file: UploadFile = File(...),
    _user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """
    Accepts an image (screenshot/photo) and uses Gemini Vision to extract
    recipient name, phone number, and address.
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an image."
        )

    try:
        image_bytes = await file.read()
        
        # Prepare the prompt for Gemini
        prompt = """
        You are an assistant for a delivery app in Nigeria.
        Extract the following details from this image:
        1. Recipient Name
        2. Recipient Phone Number (format as 080...)
        3. Dropoff Address (Extract the full address including street, area, and city)
        
        If any of these are not present, leave them empty strings.
        Return ONLY a valid JSON object with the keys: "recipient_name", "recipient_phone", "dropoff_address".
        """

        # Call Gemini with the image and prompt
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=file.content_type),
                prompt
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1 # Keep it strict and factual
            )
        )

        # Parse the JSON response
        extracted_data = json.loads(response.text)
        return extracted_data

    except json.JSONDecodeError:
        logger.error("Gemini returned invalid JSON")
        raise HTTPException(status_code=500, detail="AI could not parse the text correctly.")
    except Exception as e:
        logger.exception("AI Vision parsing failed")
        raise HTTPException(status_code=500, detail=str(e))
    
@router.post("/suggest-price")
@limiter.limit("5/minute")                  # ← limiter decorator SECOND. Example: Max 5 AI price suggestions per minute per IP
async def suggest_price(
    request: Request,                       # ← REQUIRED: slowapi needs this
    payload: PriceSuggestionRequest,
    _user: User = Depends(get_current_user),
) -> dict[str, int]:
    """
    Uses Gemini to estimate a fair delivery price based on Ekiti State distances and in Nigeria as a whole.
    """
    prompt = f"""
    You are a delivery pricing expert in Nigeria.
    Calculate a fair delivery price in Naira (₦) for the following route:
    
    Pickup: {payload.pickup_address}
    Dropoff: {payload.dropoff_address}
    Item Size: {payload.item_size.value}
    
    Base your estimate on:
    - Estimated distance (Use your knowledge of Nigerian geography, whether it's Lagos, Abuja, or Ekiti)
    - Typical motorcycle fuel costs
    - The item size (Small = -10%, Large = +20%)
    - Base price should be around 1000 Naira for short distances within a city.
    
    Return ONLY a valid JSON object with a single key "suggested_price" containing an integer. Do not use markdown formatting.
    Example: {{"suggested_price": 1500}}
    """

    try:
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.7
            )
        )
        
        # Clean the response in case Gemini wrapped it in markdown
        raw_text = response.text.strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text.replace("```json", "").replace("```", "").strip()
        
        result = json.loads(raw_text)
        return result
        
    except Exception as e:
        logger.error(f"Price suggestion failed: {e}")
        
        # Dynamic fallback based on address length so it doesn't always show 1500
        base_price = 1200 + (len(payload.pickup_address) + len(payload.dropoff_address)) * 10
        if payload.item_size.value == 'large':
            base_price += 500
        elif payload.item_size.value == 'medium':
            base_price += 200
            
        return {"suggested_price": base_price}
    
# messaage summerizer at admin 
@router.post("/summarize-dispute/{order_id}")
@limiter.limit("10/minute")    
async def summarize_dispute(
    request: Request,  
    order_id: str,
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, str]:
    """
    Reads the order chat and dispute reason, and uses Gemini to summarize.
    """
    # 1. Fetch the order
    order = (await db.execute(select(Order).where(Order.id == order_id))).scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    # 2. Fetch the chat history
    stmt = select(Message).where(Message.order_id == order_id).order_by(Message.created_at.asc())
    result = await db.execute(stmt)
    messages = result.scalars().all()

    # 3. Format chat for the AI
    chat_text = "\n".join([
        f"[{m.sender_id[:8]}]: {m.content}" for m in messages if m.message_type != 'system'
    ])
    
    if not chat_text:
        chat_text = "No direct chat between customer and rider."

    # 4. Ask Gemini to summarize
    prompt = f"""
    You are an impartial mediator for a delivery platform in Nigeria.
    An order is currently in dispute. Review the reason and the chat history below.

    Order Code: {order.order_code}
    Customer's Reason for Dispute: "{order.dispute_reason}"
    
    Chat History:
    {chat_text}

    Provide a concise summary of the situation in exactly 3 bullet points.
    Focus on facts: what the customer claims, what the rider claims, and the current status.
    Do not use any markdown formatting like bolding (**). Just plain text bullets.
    """

    try:
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.3)
        )
        return {"summary": response.text}
    except Exception as e:
        logger.error(f"AI Summarization failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to summarize dispute. Please try again.")
    
@router.post("/verify-delivery-photo")
@limiter.limit("10/minute")
async def verify_delivery_photo(
    request: Request,
    file: UploadFile = File(...),
    _user: User = Depends(get_current_user),
) -> dict[str, str]:
    """
    Uses Gemini Vision to verify that a photo looks like a valid delivery.
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image.")

    try:
        image_bytes = await file.read()
        
        prompt = """
        You are a delivery verification AI. 
        A rider has arrived at the dropoff location.
        Look at this image. Does it show evidence of a delivery handover?
        
        Valid examples: 
        - A package (bag, box, envelope).
        - A hand holding the package.
        - A person receiving the package.
        - A gate, a street, or a security post (if meeting at a junction).
        
        Invalid examples:
        - A selfie of the rider's face.
        - A blank wall.
        - A picture of a motorcycle or dashboard.
        
        Answer strictly with ONE word: either "VALID" or "INVALID".
        """

        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=file.content_type),
                prompt
            ]
        )
        
        result = response.text.strip().upper()
        is_valid = "VALID" in result
        
        return {"status": "VALID" if is_valid else "INVALID"}
    except Exception as e:
        logger.error(f"AI Photo verification failed: {e}")
        # Fallback to valid so we don't block riders if AI is down
        return {"status": "VALID"} 