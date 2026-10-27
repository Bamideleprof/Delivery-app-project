"""
Generator — retrieved chunks + question → grounded answer.
"""

import asyncio
import logging

from google import genai
from google.genai import types

from app.config import get_settings
from app.rag.config import SYSTEM_PROMPT, build_user_prompt

logger = logging.getLogger(__name__)
settings = get_settings()

_client: genai.Client | None = None

ESCALATION_PHRASE: str = "I don't have that information"


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        # Timeout is in MILLISECONDS. 60000ms = 60 seconds.
        # This gives Google enough time to respond even if it's busy.
        _client = genai.Client(
            api_key=settings.GEMINI_API_KEY,
            http_options=types.HttpOptions(timeout=60000)
        )
    return _client


async def generate_answer(
    question: str,
    chunks: list[str],
) -> str:
    client: genai.Client = _get_client()
    prompt: str = build_user_prompt(question, chunks)

    def _call() -> str:
        try:
            # Using the Interactions API as recommended by Google
            interaction = client.interactions.create(
                model=settings.GEMINI_MODEL,
                system_instruction=SYSTEM_PROMPT,
                input=prompt,
            )
            return interaction.output_text or ""
        except Exception as e:
            logger.error(f"Gemini API Error: {e}")
            raise e

    try:
        answer: str = await asyncio.to_thread(_call)
        return answer.strip()
    except Exception:
        return (
            "I'm sorry, my AI brain is a little overloaded right now. "
            "Please try your question again in a minute, or contact our human support team on WhatsApp."
        )


def is_escalation(answer: str) -> bool:
    return ESCALATION_PHRASE.lower() in answer.lower()