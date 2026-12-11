"""Long-term memory management API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_authenticated_user_id
from app.database import get_db
from app.schemas.common import ErrorResponse
from app.schemas.memory import (
    DeleteMemoryResponse,
    MEMORY_CATEGORY_DEFINITIONS,
    MemoryCategoriesResponse,
    MemoryCategoryInfo,
    MemoryItemResponse,
    MemoryListResponse,
    MemorySummaryResponse,
    MemoryUpdateRequest,
    UserProfileResponse,
)
from app.services.memory_service import MemoryNotFoundError, MemoryService
from app.services.memory_validation_service import MemoryValidationError

router = APIRouter(prefix="/memory", tags=["Memory"])


@router.get(
    "/categories",
    response_model=MemoryCategoriesResponse,
    summary="List available long-term memory categories",
)
def get_memory_categories() -> MemoryCategoriesResponse:
    """Return supported memory categories and descriptions."""
    return MemoryCategoriesResponse(
        categories=[MemoryCategoryInfo(**item) for item in MEMORY_CATEGORY_DEFINITIONS]
    )


@router.get(
    "",
    response_model=MemoryListResponse,
    responses={400: {"model": ErrorResponse}},
    summary="List stored long-term memories for the current user",
)
def list_memories(
    category: str | None = Query(default=None),
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> MemoryListResponse:
    """Return memories strictly scoped to user_id, optionally filtered by category."""
    service = MemoryService(db)
    try:
        records = service.get_user_memories(user_id, category=category)
    except MemoryValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"status": "error", "error_code": "invalid_memory_category", "message": str(exc)},
        ) from exc

    items = [service.to_item_response(record) for record in records]
    return MemoryListResponse(user_id=user_id, total=len(items), memories=items)


@router.get(
    "/summary",
    response_model=MemorySummaryResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Return a concise summary of the user's learning profile",
)
def get_memory_summary(
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> MemorySummaryResponse:
    """Return category counts, profile highlights, and summary text."""
    service = MemoryService(db)
    return service.get_memory_summary(user_id)


@router.get(
    "/profile",
    response_model=UserProfileResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Return the user's stored placement profile",
)
def get_memory_profile(
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Return structured student profile fields scoped to user_id."""
    service = MemoryService(db)
    return service.get_user_profile(user_id)


@router.put(
    "/{memory_id}",
    response_model=MemoryItemResponse,
    responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Update an existing memory owned by the current user",
)
def update_memory(
    memory_id: str,
    payload: MemoryUpdateRequest,
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> MemoryItemResponse:
    """Edit a memory value/category and record user correction feedback."""
    service = MemoryService(db)
    try:
        updated = service.update_memory(
            user_id,
            memory_id,
            memory_value=payload.memory_value,
            category=payload.category,
            feedback_text=payload.feedback_text,
        )
    except MemoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "error_code": "memory_not_found", "message": str(exc)},
        ) from exc
    except MemoryValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"status": "error", "error_code": "invalid_memory_value", "message": str(exc)},
        ) from exc

    return service.to_item_response(updated)


@router.delete(
    "/{memory_id}",
    response_model=DeleteMemoryResponse,
    responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Delete a single memory belonging to the current user",
)
def delete_single_memory(
    memory_id: str,
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> DeleteMemoryResponse:
    """Remove an individual memory strictly belonging to user_id."""
    service = MemoryService(db)
    try:
        deleted = service.delete_memory(user_id, memory_id)
    except MemoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "error_code": "memory_not_found", "message": str(exc)},
        ) from exc

    return DeleteMemoryResponse(
        message="Memory deleted successfully.",
        deleted_count=deleted,
    )


@router.delete(
    "",
    response_model=DeleteMemoryResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Delete all memories belonging to the current user",
)
def delete_all_user_memories(
    confirm: bool = Query(default=False, description="Must be true to delete all memories."),
    user_id: str = Depends(get_authenticated_user_id),
    db: Session = Depends(get_db),
) -> DeleteMemoryResponse:
    """Clear all stored memories for user_id after explicit confirmation."""
    if not confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "error_code": "confirmation_required",
                "message": "Confirmation is required (?confirm=true) to delete all memories.",
            },
        )

    service = MemoryService(db)
    deleted = service.delete_all_memories(user_id)
    return DeleteMemoryResponse(
        message="All user memories have been deleted. Conversation history was preserved.",
        deleted_count=deleted,
    )
