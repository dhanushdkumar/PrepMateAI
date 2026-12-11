"""Learning roadmap planning API routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_authenticated_user_id
from app.api.routes.chat import get_ai_provider
from app.database import get_db
from app.schemas.common import ErrorResponse
from app.schemas.planning import PlanningGenerateRequest, PlanningGenerateResponse
from app.services.ai_response_service import AIResponseService
from app.services.ai_provider import AIProvider, AIProviderError

router = APIRouter(prefix="/planning", tags=["Planning"])


@router.post(
    "/generate",
    response_model=PlanningGenerateResponse,
    responses={
        400: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Generate a structured placement preparation roadmap",
)
def generate_learning_plan(
    payload: PlanningGenerateRequest,
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
    ai_provider: AIProvider = Depends(get_ai_provider),
) -> PlanningGenerateResponse:
    """Generate a personalized, task-level placement roadmap using the AI provider."""
    service = AIResponseService(db=db, ai_provider=ai_provider)
    try:
        return service.generate_direct_plan(payload, user_id=user_id)
    except AIProviderError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"status": "error", "error_code": exc.error_code, "message": exc.message},
        ) from exc
