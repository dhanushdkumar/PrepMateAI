"""End-to-end tests for registration, cookie sessions, CSRF, and account isolation."""

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.database.session import Base, get_db
from app.main import app
from app.models.learning import LearningActivity
from app.models.memory import UserMemory
from app.models.user import User

PASSWORD = "S0lid!Passphrase_82"


@pytest.fixture()
def auth_client(tmp_path, require_real_auth):
    """Use a temporary SQLite database and the real token dependency."""
    engine = create_engine(
        f"sqlite:///{tmp_path / 'auth.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, session_factory
    app.dependency_overrides.pop(get_db, None)
    engine.dispose()


def register(client: TestClient, *, full_name: str, email: str, username: str) -> dict:
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "username": username,
            "password": PASSWORD,
            "confirm_password": PASSWORD,
        },
    )
    assert response.status_code == 201
    return response.json()["user"]


def test_registration_validation_and_duplicate_conflicts(auth_client):
    client, _session_factory = auth_client
    user = register(
        client,
        full_name="Ada Lovelace",
        email="Ada@example.com",
        username="Ada_L",
    )
    assert user["email"] == "ada@example.com"
    assert user["username"] == "ada_l"
    assert "password" not in user
    assert "password_hash" not in user

    duplicate_email = client.post(
        "/api/auth/register",
        json={
            "full_name": "Another User",
            "email": "ADA@EXAMPLE.COM",
            "username": "different_name",
            "password": PASSWORD,
            "confirm_password": PASSWORD,
        },
    )
    assert duplicate_email.status_code == 409
    assert duplicate_email.json()["detail"]["field"] == "email"

    duplicate_username = client.post(
        "/api/auth/register",
        json={
            "full_name": "Another User",
            "email": "another@example.com",
            "username": "ADA_L",
            "password": PASSWORD,
            "confirm_password": PASSWORD,
        },
    )
    assert duplicate_username.status_code == 409
    assert duplicate_username.json()["detail"]["field"] == "username"

    weak_password = client.post(
        "/api/auth/register",
        json={
            "full_name": "Another User",
            "email": "weak@example.com",
            "username": "weak_user",
            "password": "short",
            "confirm_password": "short",
        },
    )
    assert weak_password.status_code == 422

    missing_field = client.post("/api/auth/register", json={"email": "missing@example.com"})
    assert missing_field.status_code == 422


def test_login_cookie_session_csrf_logout_and_per_account_data_isolation(auth_client):
    client_a, session_factory = auth_client
    user_a = register(
        client_a,
        full_name="Ada Lovelace",
        email="ada@example.com",
        username="ada_l",
    )
    client_b = TestClient(app)
    user_b = register(
        client_b,
        full_name="Grace Hopper",
        email="grace@example.com",
        username="grace_h",
    )

    with session_factory() as db:
        db.add(
            UserMemory(
                user_id=user_a["id"],
                category="strengths",
                memory_key="algorithms",
                memory_value="Enjoys algorithm practice",
                confidence=0.9,
                source="explicit_user_statement",
            )
        )
        db.add(
            LearningActivity(
                user_id=user_a["id"],
                activity_type="practice",
                activity_title="Graph traversal review",
                topic="Graphs",
                difficulty="beginner",
                status="pending",
                completion_percentage=0,
                time_spent=0,
            )
        )
        db.commit()

    invalid_login = client_a.post(
        "/api/auth/login",
        json={"email": "ada@example.com", "password": "Incorrect!Passphrase_7"},
    )
    assert invalid_login.status_code == 401
    assert "password" not in invalid_login.json()

    no_auth = client_a.get("/api/learning/performance")
    assert no_auth.status_code == 401
    assert client_a.get("/api/memory").status_code == 401

    login_response = client_a.post(
        "/api/auth/login",
        json={"email": "ADA@example.com", "password": PASSWORD},
    )
    assert login_response.status_code == 200
    assert "httponly" in login_response.headers["set-cookie"].lower()
    assert "password_hash" not in login_response.json()["user"]
    assert "password" not in login_response.json()["user"]

    me_response = client_a.get("/api/auth/me")
    assert me_response.status_code == 200
    csrf_token = me_response.json()["csrf_token"]
    assert me_response.json()["user"]["id"] == user_a["id"]

    memory_response = client_a.get(
        "/api/memory",
        headers={"X-User-Id": user_b["id"]},
    )
    assert memory_response.status_code == 200
    assert memory_response.json()["total"] == 1
    assert memory_response.json()["user_id"] == user_a["id"]
    assert len(client_a.get("/api/learning/activities").json()["activities"]) == 1
    assert client_a.get("/api/learning/performance").status_code == 200

    missing_csrf = client_a.post("/api/auth/logout")
    assert missing_csrf.status_code == 403
    logout_response = client_a.post(
        "/api/auth/logout",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert logout_response.status_code == 200
    assert client_a.get("/api/auth/me").status_code == 401
    assert client_a.get("/api/memory").status_code == 401

    login_b = client_b.post(
        "/api/auth/login",
        json={"email": "grace@example.com", "password": PASSWORD},
    )
    assert login_b.status_code == 200
    assert login_b.json()["user"]["id"] == user_b["id"]
    assert client_b.get("/api/memory").json()["total"] == 0
    assert client_b.get("/api/learning/activities").json()["activities"] == []


def test_inactive_and_invalid_or_expired_access_tokens_are_rejected(auth_client):
    client, session_factory = auth_client
    user = register(
        client,
        full_name="Katherine Johnson",
        email="katherine@example.com",
        username="katherine_j",
    )
    with session_factory() as db:
        account = db.query(User).filter(User.id == user["id"]).one()
        account.is_active = False
        db.commit()

    inactive_login = client.post(
        "/api/auth/login",
        json={"email": "katherine@example.com", "password": PASSWORD},
    )
    assert inactive_login.status_code == 403

    invalid_client = TestClient(app)
    invalid_client.cookies.set(get_settings().AUTH_COOKIE_NAME, "not-a-valid-token")
    assert invalid_client.get("/api/auth/me").status_code == 401

    expired_client = TestClient(app)
    expired_token = jwt.encode(
        {"sub": user["id"], "exp": 1, "type": "access"},
        get_settings().jwt_signing_secret,
        algorithm="HS256",
    )
    expired_client.cookies.set(get_settings().AUTH_COOKIE_NAME, expired_token)
    assert expired_client.get("/api/auth/me").status_code == 401
