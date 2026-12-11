"""Chat API routes for PrepMate AI."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_authenticated_user_id
from app.database import get_db
from app.schemas.chat import (
    ChatMessageRequest,
    ChatMessageResponse,
    ConversationHistoryResponse,
)
from app.schemas.common import ErrorResponse
from app.services.ai_response_service import AIResponseService
from app.services.conversation_service import ConversationNotFoundError
from app.services.ai_provider import AIProvider, AIProviderError

router = APIRouter(prefix="/chat", tags=["Chat"])


def get_ai_provider() -> AIProvider:
    """Dependency provider for the configured AI provider (overridable in tests)."""
    return AIProvider()


@router.post(
    "/message",
    response_model=ChatMessageResponse,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Send a message to the PrepMate AI agent",
)
def send_chat_message(
    payload: ChatMessageRequest,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
    ai_provider: AIProvider = Depends(get_ai_provider),
) -> ChatMessageResponse:
    """Process a student message through the stateful PrepMate AI agent workflow."""
    service = AIResponseService(db=db, ai_provider=ai_provider)
    try:
        return service.handle_chat_message(
            payload,
            user_id=user_id,
            background_tasks=background_tasks,
        )
    except ConversationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "error_code": "conversation_not_found", "message": str(exc)},
        ) from exc
    except AIProviderError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"status": "error", "error_code": exc.error_code, "message": exc.message},
        ) from exc


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationHistoryResponse,
    responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Retrieve conversation history by conversation ID",
)
def get_conversation_history(
    conversation_id: str,
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> ConversationHistoryResponse:
    """Return persisted messages and context for an existing conversation."""
    service = AIResponseService(db=db)
    try:
        return service.get_conversation_history(
            conversation_id,
            user_id=user_id,
        )
    except ConversationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "error_code": "conversation_not_found", "message": str(exc)},
        ) from exc
