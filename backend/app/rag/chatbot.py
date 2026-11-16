"""
Chatbot orchestrator — the RAG pipeline end to end.

    question → embed → retrieve chunks → generate → answer + sources
"""

import logging
from typing import Any, Final

from app.rag import vector_store
from app.rag import retriever
from app.rag.generator import generate_answer, is_escalation
from app.schemas.support import ActionButton

logger = logging.getLogger(__name__)

# Fallback message shown when no chunks meet the relevance threshold.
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

    Returns:
        {
            "answer": str,
            "escalated": bool,
            "sources": [{"title": str, "category": str}],
            "action": ActionButton | None
        }
    """

    if vector_store.count() == 0:
        logger.warning("RAG index is empty — ingest the corpus first.")
        return {
            "answer": _EMPTY_INDEX_MESSAGE,
            "escalated": True,
            "sources": [],
            "action": None
        }

    chunks: list[dict[str, Any]] = await retriever.retrieve(
        question, top_k=top_k
    )

    if not chunks:
        return {
            "answer": _LOW_RELEVANCE_MESSAGE,
            "escalated": True,
            "sources": [],
            "action": None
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

    # ✅ Intent detection for action buttons
    action = None
    lower_q = question.lower()
    if "wallet" in lower_q or "fund" in lower_q or "top up" in lower_q:
        action = ActionButton(label="Go to Wallet", path="/wallet")
    elif "profile" in lower_q or "bvn" in lower_q or "kyc" in lower_q:
        action = ActionButton(label="Update Profile", path="/profile")
    elif "order" in lower_q and ("track" in lower_q or "where" in lower_q):
        action = ActionButton(label="View My Orders", path="/buyer")

    return {
        "answer": answer,
        "escalated": escalated,
        "sources": sources,
        "action": action  # ✅ Pass the Pydantic model back
    }