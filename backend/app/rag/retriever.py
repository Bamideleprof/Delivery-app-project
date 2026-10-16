"""
Retriever — query → relevant knowledge-base chunks.

Embeds the user's question, queries the vector store, and returns
the top-k results filtered by minimum similarity.
"""

import logging
from typing import Any

from app.config import get_settings
from app.rag import vector_store
from app.rag.embedder import embed_text

logger = logging.getLogger(__name__)

settings = get_settings()


async def retrieve(
    question: str,
    *,
    top_k: int | None = None,
    min_similarity: float | None = None,
) -> list[dict[str, Any]]:
    """
    Retrieve the most relevant chunks for a question.

    Args:
        question: The user's raw question.
        top_k: Override the configured RAG_TOP_K.
        min_similarity: Override the configured RAG_MIN_RELEVANCE.

    Returns:
        A list of {id, text, metadata, similarity} dicts, highest
        similarity first. Empty if nothing met the threshold.
    """
    k: int = top_k if top_k is not None else settings.RAG_TOP_K
    threshold: float = (
        min_similarity
        if min_similarity is not None
        else settings.RAG_MIN_RELEVANCE
    )

    query_vector: list[float] = await embed_text(question)
    raw_hits: list[dict[str, Any]] = vector_store.query(query_vector, top_k=k)

    filtered: list[dict[str, Any]] = []
    for hit in raw_hits:
        similarity: float = 1.0 - float(hit["distance"])
        if similarity >= threshold:
            filtered.append({
                "id": hit["id"],
                "text": hit["text"],
                "metadata": hit["metadata"],
                "similarity": similarity,
            })

    logger.info(
        "Retrieved %d/%d chunks above threshold %.2f for: %s",
        len(filtered),
        len(raw_hits),
        threshold,
        question[:80],
    )
    return filtered