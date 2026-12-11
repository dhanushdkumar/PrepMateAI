"""Shared dependencies for authenticated API requests."""

import secrets

import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.database import get_db
from app.models.user import User


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={
            "status": "error",
            "error_code": "authentication_required",
            "message": "Your session is invalid or has expired. Please sign in again.",
        },
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Resolve the current account from the HttpOnly access-token cookie."""
    settings = get_settings()
    token = request.cookies.get(settings.AUTH_COOKIE_NAME)
    if not token:
        raise _unauthorized()

    try:
        user_id = decode_access_token(token)
    except (jwt.InvalidTokenError, ValueError):
        raise _unauthorized() from None

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise _unauthorized()
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "status": "error",
                "error_code": "inactive_account",
                "message": "This account is inactive. Contact support for assistance.",
            },
        )

    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        csrf_cookie = request.cookies.get(settings.CSRF_COOKIE_NAME, "")
        csrf_header = request.headers.get("X-CSRF-Token", "")
        if (
            not csrf_cookie
            or not csrf_header
            or not secrets.compare_digest(csrf_cookie, csrf_header)
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "status": "error",
                    "error_code": "csrf_validation_failed",
                    "message": "The request could not be verified. Refresh the page and try again.",
                },
            )

    return user


def get_authenticated_user_id(
    current_user: User = Depends(get_current_user),
) -> str:
    """Return the verified account ID for existing user-scoped services."""
    return current_user.id
