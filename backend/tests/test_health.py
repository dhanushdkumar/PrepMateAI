"""Verification tests for Milestone 1: health endpoint, CORS, config, and SQLite."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.database.session import get_db, verify_database_connection
from app.main import app


def test_health_check_returns_expected_payload() -> None:
    """GET /api/health returns 200 and the exact required payload."""
    with TestClient(app) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "success",
        "message": "PrepMate AI Backend is running",
    }


def test_sqlite_database_connection_succeeds() -> None:
    """SQLite engine connects and session dependency yields cleanly."""
    assert verify_database_connection() is True

    db_generator = get_db()
    session = next(db_generator)
    assert session is not None
    db_generator.close()


def test_cors_allows_local_react_origin() -> None:
    """CORS headers permit requests from the local Vite dev server."""
    with TestClient(app) as client:
        response = client.options(
            "/api/health",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_settings_validation_rejects_invalid_api_prefix() -> None:
    """Configuration validator rejects an invalid API prefix."""
    try:
        Settings(API_PREFIX="api")
    except ValueError as exc:
        assert "API_PREFIX" in str(exc)
    else:
        raise AssertionError("Expected ValueError for invalid API_PREFIX")
