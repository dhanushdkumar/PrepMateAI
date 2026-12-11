"""FastAPI application entry point for PrepMate AI."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import api_router
from app.core import get_settings
from app.database import init_db, verify_database_connection

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema and validate database connectivity during startup."""
    settings.jwt_signing_secret
    init_db()
    verify_database_connection()
    yield


def create_application() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    allowed_origins = settings.cors_origins_list
    is_prod = settings.APP_ENV == "production"

    application = FastAPI(
        title=settings.APP_NAME,
        debug=False if is_prod else settings.DEBUG,
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
        openapi_url=None if is_prod else "/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "X-CSRF-Token"],
    )

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        """Return structured 422 validation errors without exposing internals."""
        sanitized_errors = [
            {
                "field": ".".join(str(part) for part in err.get("loc", [])),
                "message": err.get("msg", "Invalid value"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "status": "error",
                "error_code": "validation_error",
                "message": "Invalid request parameters.",
                "detail": sanitized_errors,
            },
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
        """Return a safe JSON error response without leaking stack traces or secrets."""
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "status": "error",
                "error_code": "internal_server_error",
                "message": "An unexpected server error occurred. Please try again.",
            },
        )

    application.include_router(api_router, prefix=settings.API_PREFIX)
    return application


app = create_application()
