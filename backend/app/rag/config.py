"""
RAG configuration — chunk sizes, retrieval parameters, prompts.

Kept separate from the main config so RAG parameters can be tuned
without touching .env for every change.
"""

from typing import Final

# ---------- Chunking ----------

# Maximum characters per chunk. Markdown FAQ sections are naturally
# short, so this is a safety cap, not a target.
MAX_CHUNK_CHARS: Final[int] = 1500
MIN_CHUNK_CHARS: Final[int] = 40

# Filename pattern for corpus files (drives category extraction).
CORPUS_FILE_PATTERN: Final[str] = r"^(\d+)-(.+)\.md$"

# ---------- Prompts ----------

SYSTEM_PROMPT: Final[str] = """You are the official customer support assistant for delivery app, a delivery platform owned by Bamidele&sons in Ekiti State, Nigeria.

RULES — follow these strictly:

1. Answer ONLY using the information provided in the "Knowledge Base" section below.
2. If the knowledge base does not contain the answer, respond exactly with:
   "I don't have that information. Would you like me to connect you with a human agent?"
3. Never invent policies, prices, timeframes, or procedures.
4. Keep answers concise — 2 to 4 sentences unless the user asks for detail.
5. Use plain English. Be friendly but professional.
6. If the user asks about a specific order, payment, or account, tell them to use the in-app support ticket or WhatsApp — you cannot look up individual accounts.
7. Cite nothing by file name. Just answer naturally.

You serve two audiences: buyers (people ordering deliveries) and riders (motorcycle operators). Use context clues to detect which one you are talking to.
"""


def build_user_prompt(question: str, chunks: list[str]) -> str:
    """
    Compose the user-facing prompt from retrieved chunks + the question.

    Args:
        question: The user's raw question.
        chunks: Retrieved knowledge-base sections, in relevance order.

    Returns:
        A single prompt string ready to send to Gemini.
    """
    if chunks:
        knowledge_block: str = "\n\n---\n\n".join(chunks)
    else:
        knowledge_block = "(no relevant knowledge found)"

    return (
        "Knowledge Base:\n"
        f"{knowledge_block}\n\n"
        "---\n\n"
        f"User question: {question}\n\n"
        "Answer:"
    )