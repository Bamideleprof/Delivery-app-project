"""
ChromaDB wrapper for the support knowledge base.

Uses a persistent client storing data under CHROMA_DB_PATH (default
./chroma_data). One collection holds every chunk of the corpus,
tagged with metadata for filtering.
"""

import logging
from typing import Any, Final

import chromadb
from chromadb.api.models.Collection import Collection

from app.config import get_settings
from app.rag.config import MAX_CHUNK_CHARS, MIN_CHUNK_CHARS

logger = logging.getLogger(__name__)

settings = get_settings()

# Chroma opens its own SQLite-backed store, so a single client
# instance is enough for the whole process.
_client: chromadb.api.ClientAPI | None = None
_collection: Collection | None = None


def _get_collection() -> Collection:
    """Return the shared Chroma collection, creating it on first use."""
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path=settings.CHROMA_DB_PATH)
        _collection = _client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def add_chunks(
    ids: list[str],
    texts: list[str],
    vectors: list[list[float]],
    metadatas: list[dict[str, Any]],
) -> None:
    """
    Insert chunks into the collection.

    Idempotent: existing ids are overwritten.
    """
    collection: Collection = _get_collection()
    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=vectors,
        metadatas=metadatas,
    )
    logger.info("Upserted %d chunks into '%s'", len(ids), collection.name)


def query(
    vector: list[float],
    top_k: int,
    where: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """
    Query the collection for the top-k most similar chunks.

    Args:
        vector: The query embedding.
        top_k: How many results to return.
        where: Optional metadata filter (e.g. {"category": "payments"}).

    Returns:
        A list of dicts with keys: id, text, metadata, distance.
        Distance is cosine distance (0 = identical, 2 = opposite).
        Similarity score = 1 - distance.
    """
    collection: Collection = _get_collection()
    result = collection.query(
        query_embeddings=[vector],
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    hits: list[dict[str, Any]] = []
    if not result["ids"] or not result["ids"][0]:
        return hits

    for i, chunk_id in enumerate(result["ids"][0]):
        hits.append({
            "id": chunk_id,
            "text": result["documents"][0][i],
            "metadata": result["metadatas"][0][i],
            "distance": result["distances"][0][i],
        })
    return hits


def count() -> int:
    """Return the number of chunks currently stored."""
    return _get_collection().count()


def reset() -> None:
    """Delete and recreate the collection. Used by the ingest script."""
    global _collection
    client = _client or chromadb.PersistentClient(path=settings.CHROMA_DB_PATH)
    try:
        client.delete_collection(name=settings.CHROMA_COLLECTION_NAME)
        logger.info("Deleted collection '%s'", settings.CHROMA_COLLECTION_NAME)
    except Exception:
        # Deleting a non-existent collection raises — that's fine.
        pass
    _collection = None