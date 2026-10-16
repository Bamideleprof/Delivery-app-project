"""
Corpus ingestion — reads app/corpus/*.md, chunks by section, embeds,
and stores in ChromaDB.

Run manually:
    python -m app.rag.ingest

Idempotent: uses deterministic chunk ids derived from the file path
and section heading, so re-running overwrites existing chunks.
"""

import hashlib
import logging
import re
from pathlib import Path
from typing import Final

from app.rag import vector_store
from app.rag.config import CORPUS_FILE_PATTERN, MAX_CHUNK_CHARS, MIN_CHUNK_CHARS
from app.rag.embedder import embed_batch

logger = logging.getLogger(__name__)

# Corpus directory: backend/app/corpus
CORPUS_DIR: Final[Path] = Path(__file__).resolve().parent.parent / "corpus"

_FILE_RE: Final[re.Pattern[str]] = re.compile(CORPUS_FILE_PATTERN)


def _category_from_filename(path: Path) -> str:
    """Extract the category slug from a filename like '03-payments-wallet.md'."""
    match = _FILE_RE.match(path.name)
    if match:
        return match.group(2)
    return path.stem


def _split_into_sections(markdown: str) -> list[dict[str, str]]:
    """
    Split a markdown document into sections on `##` headings.

    Returns a list of {title, body} dicts.
    """
    lines: list[str] = markdown.splitlines()
    sections: list[dict[str, str]] = []
    current_title: str = ""
    current_body: list[str] = []

    for line in lines:
        if line.startswith("## "):
            # Flush previous section
            if current_title and current_body:
                body_text: str = "\n".join(current_body).strip()
                if len(body_text) >= MIN_CHUNK_CHARS:
                    sections.append({
                        "title": current_title,
                        "body": body_text[:MAX_CHUNK_CHARS],
                    })
            current_title = line[3:].strip()
            current_body = []
        else:
            current_body.append(line)

    # Flush last section
    if current_title and current_body:
        body_text = "\n".join(current_body).strip()
        if len(body_text) >= MIN_CHUNK_CHARS:
            sections.append({
                "title": current_title,
                "body": body_text[:MAX_CHUNK_CHARS],
            })

    return sections


def _chunk_id(category: str, title: str) -> str:
    """Deterministic chunk id: category + hash of title."""
    digest: str = hashlib.sha1(title.encode("utf-8")).hexdigest()[:10]
    return f"{category}::{digest}"


async def ingest_corpus(reset: bool = True) -> int:
    """
    Ingest every .md file in the corpus directory.

    Args:
        reset: If True, wipe the collection first.

    Returns:
        Total number of chunks written.
    """
    if reset:
        vector_store.reset()

    if not CORPUS_DIR.exists():
        logger.error("Corpus directory not found: %s", CORPUS_DIR)
        return 0

    files: list[Path] = sorted(CORPUS_DIR.glob("*.md"))
    if not files:
        logger.warning("No .md files found in %s", CORPUS_DIR)
        return 0

    all_ids: list[str] = []
    all_texts: list[str] = []
    all_metadatas: list[dict[str, str]] = []

    for file_path in files:
        category: str = _category_from_filename(file_path)
        raw: str = file_path.read_text(encoding="utf-8")
        sections: list[dict[str, str]] = _split_into_sections(raw)

        logger.info("File %s → %d sections", file_path.name, len(sections))

        for section in sections:
            chunk_id: str = _chunk_id(category, section["title"])
            all_ids.append(chunk_id)
            all_texts.append(f"{section['title']}\n\n{section['body']}")
            all_metadatas.append({
                "category": category,
                "title": section["title"],
                "source_file": file_path.name,
            })

    if not all_ids:
        logger.warning("No chunks extracted — corpus may be empty.")
        return 0

    logger.info("Embedding %d chunks (this may take a moment)...", len(all_ids))
    vectors: list[list[float]] = await embed_batch(all_texts)

    vector_store.add_chunks(
        ids=all_ids,
        texts=all_texts,
        vectors=vectors,
        metadatas=all_metadatas,
    )
    logger.info("Ingested %d chunks from %d files.", len(all_ids), len(files))
    return len(all_ids)


if __name__ == "__main__":
    import asyncio
    import logging as _logging

    _logging.basicConfig(
        level=_logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    total: int = asyncio.run(ingest_corpus())
    print(f"Done. {total} chunks indexed.")