"""Health-check route definitions."""

from fastapi import APIRouter

from app.schemas.health import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Backend health check")
def health_check() -> HealthResponse:
    """Return service availability status."""
    return HealthResponse(
        status="success",
        message="PrepMate AI Backend is running",
    )
