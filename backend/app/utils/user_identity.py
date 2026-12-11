"""Anonymous user UUID validation helpers for PrepMate AI."""

from uuid import UUID

from fastapi import Header, HTTPException, Query, status


class InvalidUserIdError(ValueError):
    """Raised when a user_id fails UUID format validation."""


def validate_user_id(raw_user_id: str) -> str:
    """Validate and normalize a UUID string."""
    cleaned = raw_user_id.strip()
    if not cleaned:
        raise InvalidUserIdError("User identifier must not be empty.")
    try:
        parsed = UUID(cleaned)
    except (ValueError, AttributeError, TypeError) as exc:
        raise InvalidUserIdError("Invalid user identifier format. Expected a valid UUID.") from exc
    return str(parsed)


def require_user_id(
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
    user_id: str | None = Query(default=None),
) -> str:
    """FastAPI dependency requiring a valid UUID user identifier."""
    candidate = x_user_id if x_user_id is not None else user_id
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "error_code": "missing_user_id",
                "message": "A valid X-User-Id header (UUID) is required.",
            },
        )
    try:
        return validate_user_id(candidate)
    except InvalidUserIdError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "error_code": "invalid_user_id",
                "message": str(exc),
            },
        ) from exc


def resolve_optional_user_id(
    body_user_id: str | None = None,
    header_user_id: str | None = None,
) -> str | None:
    """Validate an optional user_id supplied by header or body; return None if omitted."""
    candidate = header_user_id if header_user_id is not None else body_user_id
    if candidate is None:
        return None
    try:
        return validate_user_id(candidate)
    except InvalidUserIdError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": "error",
                "error_code": "invalid_user_id",
                "message": str(exc),
            },
        ) from exc
