"""
Support routes.

Prefix: /{API_VERSION}/support

    POST /support/ask     ask the AI assistant a question
    GET  /support/status  health check for the RAG index

Both endpoints require authentication so the assistant is only
available to registered buyers and riders.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.rag import vector_store
from app.rag.chatbot import answer_question
from app.schemas.support import (
    SupportAskRequest,
    SupportAskResponse,
    SupportSource,
    SupportStatusResponse,
)

router: APIRouter = APIRouter(prefix="/support", tags=["support"])


@router.post(
    "/ask",
    response_model=SupportAskResponse,
    summary="Ask the AI support assistant a question.",
    description=(
        "The assistant answers only from the platform's knowledge base. "
        "If it cannot help, `escalated` is true and the user should be "
        "directed to a human agent."
    ),
)
async def ask_endpoint(
    payload: SupportAskRequest,
    _user: Annotated[User, Depends(get_current_user)],
) -> SupportAskResponse:
    result = await answer_question(payload.question)
    return SupportAskResponse(
        answer=result["answer"],
        escalated=result["escalated"],
        sources=[SupportSource(**s) for s in result["sources"]],
    )


@router.get(
    "/status",
    response_model=SupportStatusResponse,
    summary="Return RAG index status.",
)
async def status_endpoint(
    _user: Annotated[User, Depends(get_current_user)],
    _db: Annotated[AsyncSession, Depends(get_db)],
) -> SupportStatusResponse:
    count: int = vector_store.count()
    return SupportStatusResponse(indexed_chunks=count, ready=count > 0)