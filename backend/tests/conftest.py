"""Compatibility identity fixture for pre-authentication feature tests."""

from uuid import UUID

import pytest
from fastapi import Header, HTTPException, status

from app.api.dependencies import get_current_user
from app.main import app
from app.models.user import User


@pytest.fixture(autouse=True)
def legacy_identity_for_feature_tests():
    """Keep legacy feature tests focused on their behavior; auth tests opt out explicitly."""

    def test_user(x_user_id: str | None = Header(default=None, alias="X-User-Id")) -> User:
        candidate = x_user_id or "00000000-0000-4000-8000-000000000001"
        try:
            normalized_id = str(UUID(candidate.strip()))
        except (ValueError, AttributeError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid test user identifier.",
            ) from None
        return User(
            id=normalized_id,
            full_name="Feature Test User",
            email="feature-test@example.test",
            username="feature_test",
            password_hash="",
            is_active=True,
        )

    app.dependency_overrides[get_current_user] = test_user
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture()
def require_real_auth():
    """Remove the legacy identity override for tests exercising real authentication."""
    app.dependency_overrides.pop(get_current_user, None)
    yield
