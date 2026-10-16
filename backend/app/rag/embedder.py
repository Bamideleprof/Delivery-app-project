"""
Gemini embedding wrapper.

Wraps `client.models.embed_content` from google-genai. Runs the SDK
call in a thread so it does not block FastAPI's event loop.
"""

import asyncio
import logging
from typing import Final

from google import genai

from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

# Singleton client. Reused across requests; the SDK manages its own
# HTTP connection pool internally.
_client: genai.Client | None = None


def _get_client() -> genai.Client:
    """Return the shared Gemini client, creating it on first use."""
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


async def embed_text(text: str) -> list[float]:
    """
    Embed a single string.

    Args:
        text: The string to embed.

    Returns:
        A 3072-dimensional vector as a list of floats.

    Raises:
        RuntimeError: If the embedding call fails.
    """
    if not text.strip():
        raise ValueError("Cannot embed empty text.")

    client: genai.Client = _get_client()

    def _call() -> list[float]:
        result = client.models.embed_content(
            model=settings.GEMINI_EMBEDDING_MODEL,
            contents=text,
        )
        return list(result.embeddings[0].values)

    try:
        return await asyncio.to_thread(_call)
    except Exception as exc:
        logger.exception("Gemini embedding failed")
        raise RuntimeError(f"Embedding failed: {exc}") from exc


async def embed_batch(texts: list[str]) -> list[list[float]]:
    """
    Embed a list of strings sequentially.

    Sequential rather than concurrent to avoid hitting Gemini's
    per-minute rate limit during ingestion.
    """
    vectors: list[list[float]] = []
    for text in texts:
        vector: list[float] = await embed_text(text)
        vectors.append(vector)
    return vectors