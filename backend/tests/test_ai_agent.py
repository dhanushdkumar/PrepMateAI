"""Automated tests for AIProvider, PlacementAgent, Chat, and Planning APIs."""

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.routes.chat import get_ai_provider
from app.core.config import Settings
from app.database.session import Base, get_db
from app.main import app
from app.schemas.chat import ClarificationModelOutput, GoalAnalysisModelOutput
from app.schemas.memory import MemoryExtractionModelOutput
from app.schemas.planning import RoadmapGenerationModelOutput
from app.services.ai_provider import (
    AIConfigError,
    AIInvalidResponseError,
    AIProvider,
    AIRateLimitError,
)


class FakeClientWithResponses:
    """Mock Groq SDK client returning queued completion payloads."""

    def __init__(self, payloads: list[str] | None = None, error: Exception | None = None) -> None:
        self._payloads = list(payloads or [])
        self._error = error
        self.calls: list[dict] = []
        self.chat = SimpleNamespace(completions=self)

    def create(self, **kwargs) -> SimpleNamespace:
        self.calls.append(kwargs)
        if self._error is not None:
            raise self._error
        text = self._payloads.pop(0) if self._payloads else ""
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=text))]
        )


class FakeAIProvider(AIProvider):
    """Deterministic test double overriding AIProvider.generate_structured."""

    def __init__(self, scripted_outputs: list[object]) -> None:
        super().__init__(
            settings=Settings(
                GROQ_API_KEY="test-key-not-used",
                GROQ_MODEL="openai/gpt-oss-20b",
            )
        )
        self._scripted = list(scripted_outputs)
        self.prompts_seen: list[str] = []

    def generate_structured(self, *, prompt: str, response_schema, **kwargs):
        self.prompts_seen.append(prompt)
        if response_schema is MemoryExtractionModelOutput and (
            not self._scripted or not isinstance(self._scripted[0], dict) or "memories" not in self._scripted[0]
        ):
            return MemoryExtractionModelOutput(memories=[])
        if not self._scripted:
            raise AssertionError("No scripted AI output left for test.")
        next_item = self._scripted.pop(0)
        if isinstance(next_item, Exception):
            raise next_item
        return response_schema.model_validate(next_item)


@pytest.fixture()
def test_client_factory(tmp_path):
    """Provide an isolated SQLite DB per test and clean FastAPI dependency overrides."""
    db_file = tmp_path / "test_prepmate.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    def _create_client(fake_provider: AIProvider | None = None) -> TestClient:
        if fake_provider is not None:
            app.dependency_overrides[get_ai_provider] = lambda: fake_provider
        return TestClient(app)

    yield _create_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def test_ai_provider_configuration_and_missing_api_key() -> None:
    """Missing or placeholder provider keys raise a safe configuration error."""
    unconfigured = Settings(GROQ_API_KEY="your_api_key_here")
    assert unconfigured.is_ai_configured is False
    groq_placeholder = Settings(GROQ_API_KEY="your_groq_api_key_here")
    assert groq_placeholder.is_ai_configured is False

    configured = Settings(GROQ_API_KEY="gsk-sample-key")
    assert configured.is_ai_configured is True

    service = AIProvider(settings=unconfigured)
    with pytest.raises(AIConfigError) as exc_info:
        service.generate_structured(prompt="Hello", response_schema=ClarificationModelOutput)
    assert "your_api_key_here" not in exc_info.value.message

    placeholder_service = AIProvider(settings=groq_placeholder)
    with pytest.raises(AIConfigError):
        placeholder_service.generate_text("Hello")


def test_ai_provider_rejects_invalid_model_json_response() -> None:
    """Malformed provider JSON raises AIInvalidResponseError instead of crashing."""
    fake_client = FakeClientWithResponses(payloads=["not valid json at all"])
    service = AIProvider(
        settings=Settings(GROQ_API_KEY="dummy-key", GROQ_MODEL="openai/gpt-oss-20b"),
        client=fake_client,
    )

    with pytest.raises(AIInvalidResponseError):
        service.generate_structured(
            prompt="Analyze goal",
            response_schema=GoalAnalysisModelOutput,
        )


def test_ai_provider_strips_markdown_fences_and_validates_schema() -> None:
    """Markdown-fenced JSON is cleaned and validated via Pydantic."""
    fenced_payload = (
        "```json\n"
        + json.dumps(
            {
                "message": "Which role are you targeting?",
                "intent": "goal_clarification",
                "requires_clarification": True,
                "suggested_actions": ["Java Developer", "Python Developer"],
            }
        )
        + "\n```"
    )
    fake_client = FakeClientWithResponses(payloads=[fenced_payload])
    service = AIProvider(
        settings=Settings(GROQ_API_KEY="dummy-key", GROQ_MODEL="openai/gpt-oss-20b"),
        client=fake_client,
    )

    parsed = service.generate_structured(
        prompt="I want to prepare",
        response_schema=ClarificationModelOutput,
    )
    assert parsed.requires_clarification is True
    assert parsed.suggested_actions == ["Java Developer", "Python Developer"]
    assert fake_client.calls[0]["model"] == "openai/gpt-oss-20b"
    assert fake_client.calls[0]["response_format"] == {"type": "json_object"}


def test_chat_endpoint_rejects_empty_message(test_client_factory) -> None:
    """Blank or whitespace-only chat messages fail Pydantic request validation (422)."""
    fake_provider = FakeAIProvider([])
    with test_client_factory(fake_provider) as client:
        response = client.post("/api/chat/message", json={"message": "   "})
    assert response.status_code == 422


def test_chat_endpoint_handles_missing_api_key_gracefully(test_client_factory) -> None:
    """When the provider key is missing, endpoint returns safe 503 JSON without secrets."""
    unconfigured_service = AIProvider(settings=Settings(GROQ_API_KEY="your_api_key_here"))
    with test_client_factory(unconfigured_service) as client:
        response = client.post(
            "/api/chat/message",
            json={"message": "I want to prepare for Java interviews"},
        )

    assert response.status_code == 503
    detail = response.json()["detail"]
    assert detail["error_code"] == "ai_not_configured"
    assert "your_api_key_here" not in detail["message"]


def test_chat_endpoint_handles_rate_limit_safely(test_client_factory) -> None:
    """Provider rate-limit errors map cleanly to HTTP 429."""
    fake_provider = FakeAIProvider([AIRateLimitError()])
    with test_client_factory(fake_provider) as client:
        response = client.post(
            "/api/chat/message",
            json={"message": "I want to prepare for placements"},
        )

    assert response.status_code == 429
    assert response.json()["detail"]["error_code"] == "ai_rate_limit"


def test_chat_clarification_then_roadmap_preserves_conversation_context(test_client_factory) -> None:
    """Multi-turn chat clarifies missing info first, then generates a structured roadmap."""
    turn_1_analysis = {
        "intent": "goal_clarification",
        "is_placement_goal": True,
        "has_sufficient_information": False,
        "missing_fields": ["target_role", "programming_language", "skill_level", "daily_study_hours"],
        "collected_information": {
            "career_objective": "Campus placement preparation",
            "target_role": None,
            "programming_language": None,
            "skill_level": None,
            "interview_requirements": None,
            "daily_study_hours": None,
            "target_date": None,
        },
    }
    turn_1_clarification = {
        "message": "Great! Which role are you targeting?",
        "intent": "goal_clarification",
        "requires_clarification": True,
        "suggested_actions": ["Java Developer", "Python Developer", "Full Stack Developer"],
    }

    turn_2_analysis = {
        "intent": "roadmap_generation",
        "is_placement_goal": True,
        "has_sufficient_information": True,
        "missing_fields": [],
        "collected_information": {
            "career_objective": "Java Developer placement",
            "target_role": "Java Developer",
            "programming_language": "Java",
            "skill_level": "beginner",
            "interview_requirements": "DSA + Core Java + SQL",
            "daily_study_hours": 3.0,
            "target_date": "2027-01-15",
        },
    }
    turn_2_roadmap = {
        "message": "Here is your personalized 6-week Java Developer placement roadmap.",
        "roadmap": {
            "roadmap_title": "Java Developer Placement Roadmap",
            "target_role": "Java Developer",
            "skill_level": "beginner",
            "daily_study_hours": 3.0,
            "target_date": "2027-01-15",
            "summary": "Structured progression across Java, DSA, SQL, and mock interviews.",
            "phases": [
                {
                    "phase_number": 1,
                    "phase_title": "Programming Fundamentals",
                    "subjects": ["Java"],
                    "topics": ["OOP", "Collections"],
                    "learning_objectives": ["Master core Java syntax and OOP design"],
                    "estimated_weeks": 2,
                    "daily_tasks": [
                        {
                            "task_id": "ignored",
                            "title": "Java OOP & Collections Practice",
                            "subject": "Java",
                            "description": "Implement classes and practice HashMap/ArrayList problems.",
                            "estimated_duration_minutes": 45,
                            "priority": "High",
                            "difficulty": "Easy",
                            "completion_status": "pending",
                        }
                    ],
                },
                {
                    "phase_number": 2,
                    "phase_title": "Data Structures and Algorithms",
                    "subjects": ["Data Structures"],
                    "topics": ["Arrays", "Trees"],
                    "learning_objectives": ["Solve foundational interview coding problems"],
                    "estimated_weeks": 2,
                    "daily_tasks": [
                        {
                            "task_id": "ignored-2",
                            "title": "Two-Pointer Array Drills",
                            "subject": "Data Structures",
                            "description": "Solve 3 two-pointer problems with complexity analysis.",
                            "estimated_duration_minutes": 60,
                            "priority": "High",
                            "difficulty": "Medium",
                            "completion_status": "pending",
                        }
                    ],
                },
            ],
        },
        "suggested_actions": ["Review Phase 1 tasks", "Ask about Java OOP questions"],
    }

    fake_provider = FakeAIProvider(
        [turn_1_analysis, turn_1_clarification, turn_2_analysis, turn_2_roadmap]
    )

    with test_client_factory(fake_provider) as client:
        resp1 = client.post("/api/chat/message", json={"message": "I want to prepare for placements."})
        assert resp1.status_code == 200
        body1 = resp1.json()
        conv_id = body1["conversation_id"]
        assert conv_id
        assert body1["requires_clarification"] is True
        assert body1["intent"] == "goal_clarification"
        assert "Java Developer" in body1["suggested_actions"]
        assert body1["roadmap"] is None

        resp2 = client.post(
            "/api/chat/message",
            json={
                "conversation_id": conv_id,
                "message": "Java Developer, beginner level, 3 hours daily by 2027-01-15",
            },
        )
        assert resp2.status_code == 200
        body2 = resp2.json()
        assert body2["conversation_id"] == conv_id
        assert body2["requires_clarification"] is False
        assert body2["intent"] == "roadmap_generation"
        assert body2["roadmap"]["target_role"] == "Java Developer"
        assert body2["roadmap"]["phases"][0]["daily_tasks"][0]["task_id"] == "task-1"
        assert body2["roadmap"]["phases"][1]["daily_tasks"][0]["task_id"] == "task-2"

        # Verify turn 2 prompt included conversation history from turn 1
        assert any("I want to prepare for placements." in p for p in fake_provider.prompts_seen[2:])

        # Retrieve persisted conversation history
        history_resp = client.get(f"/api/chat/conversations/{conv_id}")
        assert history_resp.status_code == 200
        history_body = history_resp.json()
        assert history_body["conversation_id"] == conv_id
        assert len(history_body["messages"]) == 4
        assert history_body["collected_information"]["target_role"] == "Java Developer"
        assert history_body["latest_roadmap"]["roadmap_title"] == "Java Developer Placement Roadmap"


def test_conversation_not_found_returns_404(test_client_factory) -> None:
    """Unknown conversation IDs return HTTP 404 safely."""
    with test_client_factory(FakeAIProvider([])) as client:
        get_resp = client.get("/api/chat/conversations/does-not-exist")
        post_resp = client.post(
            "/api/chat/message",
            json={"conversation_id": "does-not-exist", "message": "Hello"},
        )

    assert get_resp.status_code == 404
    assert post_resp.status_code == 404
    assert get_resp.json()["detail"]["error_code"] == "conversation_not_found"


def test_planning_generate_endpoint_returns_validated_roadmap(test_client_factory) -> None:
    """POST /api/planning/generate validates inputs and returns normalized roadmap tasks."""
    scripted_roadmap = RoadmapGenerationModelOutput.model_validate(
        {
            "message": "Generated your Java placement preparation roadmap.",
            "roadmap": {
                "roadmap_title": "Java Placement Sprint",
                "target_role": "Java Developer",
                "skill_level": "beginner",
                "daily_study_hours": 3.0,
                "target_date": "2027-01-15",
                "summary": "Focused preparation plan for Java backend placements.",
                "phases": [
                    {
                        "phase_number": 1,
                        "phase_title": "Programming Fundamentals",
                        "subjects": ["Java"],
                        "topics": ["OOP", "Exceptions"],
                        "learning_objectives": ["Write clean object-oriented Java code"],
                        "estimated_weeks": 2,
                        "daily_tasks": [
                            {
                                "task_id": "raw-a",
                                "title": "Core Java OOP Drill",
                                "subject": "Java",
                                "description": "Practice inheritance, polymorphism, and interfaces.",
                                "estimated_duration_minutes": 45,
                                "priority": "High",
                                "difficulty": "Easy",
                                "completion_status": "pending",
                            }
                        ],
                    }
                ],
            },
            "suggested_actions": ["Start Core Java OOP Drill"],
        }
    )

    fake_provider = FakeAIProvider([scripted_roadmap.model_dump()])
    with test_client_factory(fake_provider) as client:
        response = client.post(
            "/api/planning/generate",
            json={
                "goal": "Prepare for Java developer placement",
                "skill_level": "beginner",
                "daily_study_hours": 3,
                "target_date": "2027-01-15",
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["roadmap"]["phases"][0]["daily_tasks"][0]["task_id"] == "task-1"
    assert body["roadmap"]["phases"][0]["daily_tasks"][0]["completion_status"] == "pending"
