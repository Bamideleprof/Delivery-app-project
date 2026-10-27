import json
import logging
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from google import genai
from google.genai import types

from app.api.deps import get_current_user
from app.config import get_settings
from app.models.user import User

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/ai", tags=["ai"])

# Initialize the Gemini client
client = genai.Client(api_key=settings.GEMINI_API_KEY)

@router.post("/parse-address")
async def parse_address_from_image(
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