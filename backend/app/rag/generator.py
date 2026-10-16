"""
Generator — retrieved chunks + question → grounded answer.

Uses Google's Gemini Interactions API. The system prompt enforces
"answer only from the provided knowledge" so the model cannot invent
policies.
"""

import asyncio
import logging

from google import genai

from app.config import get_settings
from app.rag.config import SYSTEM_PROMPT, build_user_prompt

logger = logging.getLogger(__name__)

settings = get_settings()

_client: genai.Client | None = None

# Sentinel the system prompt instructs the model to return when the
# knowledge base doesn't cover the question.
ESCALATION_PHRASE: str = "I don't have that information"


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


async def generate_answer(
    question: str,
    chunks: list[str],
) -> str:
    """
    Generate an answer to a question using the provided knowledge chunks.

    Args:
        question: The user's raw question.
        chunks: Retrieved knowledge-base sections (text only).

    Returns:
        The model's answer as plain text. May be the escalation phrase.
    """
    client: genai.Client = _get_client()
    prompt: str = build_user_prompt(question, chunks)

    def _call() -> str:
        interaction = client.interactions.create(
            model=settings.GEMINI_MODEL,
            system_instruction=SYSTEM_PROMPT,
            input=prompt,
        )
        return interaction.output_text or ""

    try:
        answer: str = await asyncio.to_thread(_call)
    except Exception:
        logger.exception("Gemini generation failed")
        return (
            "I'm having trouble reaching the assistant right now. "
            "Please try again or contact support directly."
        )

    return answer.strip()


def is_escalation(answer: str) -> bool:
    """Return True if the model indicated it couldn't answer."""
    return ESCALATION_PHRASE.lower() in answer.lower()