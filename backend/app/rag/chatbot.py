"""
Chatbot orchestrator — the RAG pipeline end to end.

    question → embed → retrieve chunks → generate → answer + sources
"""

import logging
from typing import Any, Final

from app.rag import retriever
from app.rag.generator import generate_answer, is_escalation

logger = logging.getLogger(__name__)

# Fallback message shown when no chunks meet the relevance threshold.
# Slightly friendlier than the model's escalation phrase.
_LOW_RELEVANCE_MESSAGE: Final[str] = (
    "I couldn't find a clear answer to that in our help center. "
    "Would you like me to connect you with a human agent? "
    "You can also reach us on WhatsApp or open a support ticket in the app."
)

_EMPTY_INDEX_MESSAGE: Final[str] = (
    "The support assistant hasn't been set up yet. "
    "Please contact us directly on WhatsApp or through a support ticket."
)


async def answer_question(
    question: str,
    *,
    top_k: int | None = None,
) -> dict[str, Any]:
    """
    Answer a support question using the RAG pipeline.

    Args:
        question: The user's raw question.
        top_k: Optional override for the number of chunks to retrieve.

    Returns:
        {
            "answer": str,
            "escalated": bool,
            "sources": [{"title": str, "category": str}],
        }
    """
    from app.rag import vector_store

    if vector_store.count() == 0:
        logger.warning("RAG index is empty — ingest the corpus first.")
        return {
            "answer": _EMPTY_INDEX_MESSAGE,
            "escalated": True,
            "sources": [],
        }

    chunks: list[dict[str, Any]] = await retriever.retrieve(
        question, top_k=top_k
    )

    if not chunks:
        return {
            "answer": _LOW_RELEVANCE_MESSAGE,
            "escalated": True,
            "sources": [],
        }

    chunk_texts: list[str] = [c["text"] for c in chunks]
    answer: str = await generate_answer(question, chunk_texts)

    escalated: bool = is_escalation(answer)

    sources: list[dict[str, str]] = [
        {
            "title": str(c["metadata"].get("title", "Untitled")),
            "category": str(c["metadata"].get("category", "general")),
        }
        for c in chunks
    ]

    return {
        "answer": answer,
        "escalated": escalated,
        "sources": sources,
    }