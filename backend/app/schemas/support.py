"""
Pydantic schemas for the support chatbot.
"""
from typing import Final
from pydantic import BaseModel, Field

_MAX_QUESTION_LENGTH: Final[int] = 500

class SupportAskRequest(BaseModel):
    """Payload for POST /support/ask."""
    question: str = Field(..., min_length=3, max_length=_MAX_QUESTION_LENGTH)
    force_escalation: bool = False
    session_id: str = Field(..., description="Unique ID from the user's browser")
    role: str = "customer"

class SupportSource(BaseModel):
    """A knowledge-base section used to generate an answer."""
    title: str
    category: str

class ActionButton(BaseModel):
    label: str
    path: str

class SupportAskResponse(BaseModel):
    """Response from POST /support/ask."""
    answer: str
    escalated: bool = False
    sources: list[SupportSource] = []
    action: ActionButton | None = None

class SupportStatusResponse(BaseModel):
    """Response from GET /support/status."""
    indexed_chunks: int
    ready: bool