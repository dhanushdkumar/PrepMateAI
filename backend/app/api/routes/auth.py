"""Registration, login, session introspection, and logout endpoints."""

import logging
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_authenticated_user_id, get_current_user
from app.core.config import get_settings
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.database import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    RegistrationResponse,
    UserPublic,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    csrf_token: str,
    expires_at: datetime,
    remember_me: bool,
) -> None:
    settings = get_settings()
    cookie_options = {
        "secure": settings.cookie_secure,
        "samesite": settings.AUTH_COOKIE_SAMESITE,
        "path": "/",
    }
    response.set_cookie(
        key=settings.AUTH_COOKIE_NAME,
        value=access_token,
        httponly=True,
        max_age=max(0, int((expires_at - datetime.now(timezone.utc)).total_seconds()))
        if remember_me
        else None,
        **cookie_options,
    )
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        max_age=max(0, int((expires_at - datetime.now(timezone.utc)).total_seconds()))
        if remember_me
        else None,
        **cookie_options,
    )


def _delete_auth_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        settings.AUTH_COOKIE_NAME,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )
    response.delete_cookie(
        settings.CSRF_COOKIE_NAME,
        path="/",
        secure=settings.cookie_secure,
        httponly=False,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )


@router.post(
    "/register",
    response_model=RegistrationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a PrepMate AI account",
)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
) -> RegistrationResponse:
    """Validate uniqueness and persist an Argon2 password hash."""
    try:
        existing_email = (
            db.query(User.id)
            .filter(func.lower(User.email) == payload.email)
            .first()
        )
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "status": "error",
                    "error_code": "duplicate_email",
                    "field": "email",
                    "message": "An account with this email already exists.",
                },
            )

        existing_username = (
            db.query(User.id)
            .filter(func.lower(User.username) == payload.username)
            .first()
        )
        if existing_username:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "status": "error",
                    "error_code": "duplicate_username",
                    "field": "username",
                    "message": "This username is already taken.",
                },
            )

        user = User(
            full_name=payload.full_name,
            email=payload.email,
            username=payload.username,
            password_hash=hash_password(payload.password),
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return RegistrationResponse(
            user=UserPublic.model_validate(user),
            message="Your account was created. Sign in to continue.",
        )
    except HTTPException:
        raise
    except IntegrityError as exc:
        db.rollback()
        logger.info("Registration uniqueness conflict.")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "status": "error",
                "error_code": "registration_conflict",
                "message": "That email or username is already registered.",
            },
        ) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Database error while registering an account.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": "error",
                "error_code": "database_unavailable",
                "message": "Registration is temporarily unavailable. Please try again.",
            },
        ) from exc


@router.post("/login", response_model=AuthResponse, summary="Sign in to PrepMate AI")
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Authenticate credentials and issue an HttpOnly access-token cookie."""
    try:
        user = (
            db.query(User)
            .filter(func.lower(User.email) == payload.email)
            .first()
        )
    except SQLAlchemyError as exc:
        logger.exception("Database error while authenticating an account.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": "error",
                "error_code": "database_unavailable",
                "message": "Sign in is temporarily unavailable. Please try again.",
            },
        ) from exc

    password_is_valid = verify_password(
        payload.password,
        user.password_hash if user is not None else DUMMY_PASSWORD_HASH,
    )
    if user is None or not password_is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "status": "error",
                "error_code": "invalid_credentials",
                "message": "The email or password you entered is incorrect.",
            },
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "status": "error",
                "error_code": "inactive_account",
                "message": "This account is inactive. Contact support for assistance.",
            },
        )

    access_token, expires_at = create_access_token(
        user.id,
        remember_me=payload.remember_me,
    )
    csrf_token = secrets.token_urlsafe(32)
    _set_auth_cookies(
        response,
        access_token=access_token,
        csrf_token=csrf_token,
        expires_at=expires_at,
        remember_me=payload.remember_me,
    )
    return AuthResponse(
        user=UserPublic.model_validate(user),
        csrf_token=csrf_token,
        message="Signed in successfully.",
    )


@router.get("/me", response_model=AuthResponse, summary="Get the current account")
def get_me(
    response: Response,
    current_user: User = Depends(get_current_user),
) -> AuthResponse:
    """Return the active user and the CSRF token paired with the auth cookie."""
    settings = get_settings()
    csrf_token = secrets.token_urlsafe(32)
    # Rotate both the readable CSRF cookie and response token on session checks.
    # The access cookie remains HttpOnly and is not included in the response body.
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        path="/",
    )
    return AuthResponse(
        user=UserPublic.model_validate(current_user),
        csrf_token=csrf_token,
        message="Session is valid.",
    )


@router.post("/logout", summary="Sign out of PrepMate AI")
def logout(
    response: Response,
    _user_id: str = Depends(get_authenticated_user_id),
) -> dict[str, str]:
    """Clear the session cookies; no bearer token is exposed to JavaScript."""
    _delete_auth_cookies(response)
    return {"message": "Signed out successfully."}
