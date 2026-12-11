"""Adaptive learning, quiz, performance, feedback, and activity API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.agents.quiz_generator import QuizGenerator
from app.api.dependencies import get_authenticated_user_id
from app.api.routes.chat import get_ai_provider
from app.database import get_db
from app.schemas.common import ErrorResponse
from app.schemas.learning import (
    AdaptivePlanRequest,
    AdaptivePlanResponse,
    AdaptiveRecommendationsResponse,
    CompleteActivityRequest,
    CompleteActivityResponse,
    LearningActivityListResponse,
    LearningFeedbackCreateRequest,
    LearningFeedbackResponse,
    OverallPerformanceResponse,
    QuizGenerateRequest,
    QuizHistoryResponse,
    QuizPublicResponse,
    QuizSubmitRequest,
    QuizSubmitResponse,
    TopicPerformanceItem,
)
from app.services.adaptive_recommendation_service import (
    ActivityNotFoundError,
    AdaptiveRecommendationService,
    TopicNotFoundError,
)
from app.services.demo_seed_service import DemoSeedService
from app.services.ai_provider import AIProvider, AIProviderError
from app.services.quiz_evaluation_service import (
    QuizAlreadySubmittedError,
    QuizEvaluationService,
    QuizNotFoundError,
    QuizSubmissionValidationError,
)

router = APIRouter(prefix="/learning", tags=["Adaptive Learning"])


@router.post(
    "/quiz/generate",
    response_model=QuizPublicResponse,
    responses={
        400: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Generate a personalized adaptive quiz",
)
def generate_quiz(
    payload: QuizGenerateRequest,
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
    ai_provider: AIProvider = Depends(get_ai_provider),
) -> QuizPublicResponse:
    """Generate a personalized placement quiz without exposing correct answers."""
    generator = QuizGenerator(db=db, ai_provider=ai_provider)
    try:
        return generator.generate_quiz(user_id=user_id, payload=payload)
    except AIProviderError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"status": "error", "error_code": exc.error_code, "message": exc.message},
        ) from exc


@router.post(
    "/demo/seed",
    responses={400: {"model": ErrorResponse}},
    summary="Load repeatable Hackathon demo history (Sessions 1-4) for current user",
)
def seed_hackathon_demo(
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> dict:
    """Seed repeatable sample demo data using real scoring, feedback, and memory logic."""
    return DemoSeedService(db).seed_demo_scenario(user_id)


@router.post(
    "/demo/reset",
    responses={400: {"model": ErrorResponse}},
    summary="Reset only demo-tagged data without removing unrelated user data",
)
def reset_hackathon_demo(
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> dict:
    """Delete demo-tagged records scoped to user_id while preserving non-demo data."""
    return DemoSeedService(db).reset_demo_scenario(user_id)


@router.post(
    "/quiz/{quiz_id}/submit",
    response_model=QuizSubmitResponse,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
    summary="Submit and evaluate quiz answers on the backend",
)
def submit_quiz(
    quiz_id: str,
    payload: QuizSubmitRequest,
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> QuizSubmitResponse:
    """Evaluate submitted answers against stored correct answers and update mastery."""
    evaluator = QuizEvaluationService(db)
    try:
        return evaluator.evaluate_quiz_attempt(
            user_id=user_id,
            quiz_id=quiz_id,
            payload=payload,
        )
    except QuizNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "error_code": "quiz_not_found", "message": str(exc)},
        ) from exc
    except QuizAlreadySubmittedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"status": "error", "error_code": "quiz_already_submitted", "message": str(exc)},
        ) from exc
    except QuizSubmissionValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"status": "error", "error_code": "invalid_quiz_submission", "message": str(exc)},
        ) from exc


@router.get(
    "/quiz/history",
    response_model=QuizHistoryResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Retrieve user-scoped quiz attempt history",
)
def get_quiz_history(
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> QuizHistoryResponse:
    """Return past quiz attempts strictly belonging to user_id."""
    evaluator = QuizEvaluationService(db)
    return evaluator.get_quiz_history(user_id)


@router.get(
    "/performance",
    response_model=OverallPerformanceResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Retrieve overall deterministic learning performance",
)
def get_overall_performance(
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> OverallPerformanceResponse:
    """Return overall accuracy, trends, strong/weak topics, and learning level."""
    service = AdaptiveRecommendationService(db)
    return service.get_overall_performance(user_id)


@router.get(
    "/performance/{topic}",
    response_model=TopicPerformanceItem,
    responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Retrieve topic-specific deterministic performance",
)
def get_topic_performance(
    topic: str,
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> TopicPerformanceItem:
    """Return mastery, accuracy, and trend details for a single topic."""
    service = AdaptiveRecommendationService(db)
    try:
        return service.get_topic_performance(user_id, topic)
    except TopicNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "error_code": "topic_not_found", "message": str(exc)},
        ) from exc


@router.get(
    "/recommendations",
    response_model=AdaptiveRecommendationsResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Retrieve adaptive learning recommendations and explanations",
)
def get_adaptive_recommendations(
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> AdaptiveRecommendationsResponse:
    """Return priority topics, difficulty adjustments, and strategy insights."""
    service = AdaptiveRecommendationService(db)
    return service.get_recommendations(user_id)


@router.post(
    "/feedback",
    response_model=LearningFeedbackResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Submit student feedback on difficulty, pace, or confidence",
)
def submit_learning_feedback(
    payload: LearningFeedbackCreateRequest,
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> LearningFeedbackResponse:
    """Persist learning feedback and re-evaluate adaptive strategy."""
    service = AdaptiveRecommendationService(db)
    return service.submit_feedback(user_id, payload)


@router.get(
    "/activities",
    response_model=LearningActivityListResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Retrieve recommended and completed learning activities",
)
def get_learning_activities(
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> LearningActivityListResponse:
    """Return learning activities strictly scoped to user_id."""
    service = AdaptiveRecommendationService(db)
    return service.get_activities(user_id)


@router.post(
    "/activities/{activity_id}/complete",
    response_model=CompleteActivityResponse,
    responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Mark a learning activity as completed",
)
def complete_learning_activity(
    activity_id: str,
    payload: CompleteActivityRequest | None = None,
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> CompleteActivityResponse:
    """Mark an activity owned by user_id as completed."""
    service = AdaptiveRecommendationService(db)
    try:
        return service.complete_activity(
            user_id,
            activity_id,
            time_spent=payload.time_spent if payload else 20,
        )
    except ActivityNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "error_code": "activity_not_found", "message": str(exc)},
        ) from exc


@router.post(
    "/plan/adapt",
    response_model=AdaptivePlanResponse,
    responses={
        400: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Generate an updated adaptive preparation roadmap",
)
def adapt_learning_plan(
    payload: AdaptivePlanRequest,
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
    ai_provider: AIProvider = Depends(get_ai_provider),
) -> AdaptivePlanResponse:
    """Generate an adaptive roadmap based on memories, quiz scores, and feedback."""
    service = AdaptiveRecommendationService(db=db, ai_provider=ai_provider)
    try:
        return service.generate_adaptive_roadmap(user_id, payload)
    except AIProviderError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"status": "error", "error_code": exc.error_code, "message": exc.message},
        ) from exc


@router.post(
    "/demo/seed",
    responses={400: {"model": ErrorResponse}},
    summary="Load repeatable Hackathon demo history (Sessions 1-4) for current user",
)
def seed_hackathon_demo(
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> dict:
    """Seed repeatable sample demo data using real scoring, feedback, and memory logic."""
    return DemoSeedService(db).seed_demo_scenario(user_id)


@router.post(
    "/demo/reset",
    responses={400: {"model": ErrorResponse}},
    summary="Reset only demo-tagged data without removing unrelated user data",
)
def reset_hackathon_demo(
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> dict:
    """Delete demo-tagged records scoped to user_id while preserving non-demo data."""
    return DemoSeedService(db).reset_demo_scenario(user_id)
