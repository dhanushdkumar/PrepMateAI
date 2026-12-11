"""Automated tests for Milestone 5: Adaptive Learning Engine, Quizzes, Feedback, and Adaptation."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.routes.chat import get_ai_provider
from app.core.config import Settings
from app.database.session import Base, get_db
from app.main import app
from app.models.learning import QuizQuestion
from app.schemas.learning import GeneratedQuizModelOutput
from app.schemas.memory import MemoryExtractionModelOutput
from app.services.ai_provider import AIInvalidResponseError, AIProvider
from app.services.memory_service import MemoryService


class ScriptedAdaptiveAIProvider(AIProvider):
    """Test double returning scripted outputs or raising controlled errors without API quota."""

    def __init__(self, scripted_outputs: list[object]) -> None:
        super().__init__(
            settings=Settings(
                GROQ_API_KEY="test-key-not-used",
                GROQ_MODEL="openai/gpt-oss-20b",
            )
        )
        self._scripted = list(scripted_outputs)
        self.calls: list[dict] = []

    def generate_structured(self, *, prompt: str, response_schema, **kwargs):
        self.calls.append({"schema": response_schema.__name__, "prompt": prompt})
        if response_schema is MemoryExtractionModelOutput and (
            not self._scripted
            or not isinstance(self._scripted[0], dict)
            or "memories" not in self._scripted[0]
        ):
            return MemoryExtractionModelOutput(memories=[])
        if not self._scripted:
            raise AssertionError(f"No scripted output left for {response_schema.__name__}")
        item = self._scripted.pop(0)
        if isinstance(item, Exception):
            raise item
        return response_schema.model_validate(item)


@pytest.fixture()
def adaptive_db(tmp_path):
    """Create an isolated temporary SQLite database for Milestone 5 tests."""
    db_path = tmp_path / "test_adaptive.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestingSessionLocal

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def _sample_quiz_payload(topic: str, difficulty: str = "beginner", count: int = 4) -> dict:
    questions = []
    for idx in range(1, count + 1):
        questions.append(
            {
                "question_type": "mcq",
                "question_text": f"{topic} sample question {idx} ({difficulty})?",
                "options": [
                    f"Correct Option {idx}",
                    f"Wrong A {idx}",
                    f"Wrong B {idx}",
                    f"Wrong C {idx}",
                ],
                "correct_answer": f"Correct Option {idx}",
                "explanation": f"Option {idx} is correct because it satisfies {topic} rules.",
                "difficulty": difficulty,
                "topic": topic,
            }
        )
    return {"title": f"{topic} {difficulty.title()} Quiz", "questions": questions}


def _sample_roadmap_payload(title: str, target_role: str, difficulty: str, summary: str, task_title: str) -> dict:
    return {
        "message": summary,
        "roadmap": {
            "roadmap_title": title,
            "target_role": target_role,
            "skill_level": difficulty,
            "daily_study_hours": 3.0,
            "target_date": "2027-01-15",
            "summary": summary,
            "phases": [
                {
                    "phase_number": 1,
                    "phase_title": f"{task_title} Phase",
                    "subjects": ["Java"],
                    "topics": [task_title],
                    "learning_objectives": [f"Master {task_title}"],
                    "estimated_weeks": 2,
                    "daily_tasks": [
                        {
                            "task_id": "t-1",
                            "title": task_title,
                            "subject": "Java",
                            "description": f"Practice {task_title} with hands-on coding drills.",
                            "estimated_duration_minutes": 45,
                            "priority": "High",
                            "difficulty": "Easy" if difficulty == "beginner" else "Medium",
                            "completion_status": "pending",
                        }
                    ],
                }
            ],
        },
        "suggested_actions": ["Take adaptive quiz", "Review roadmap"],
    }


def test_quiz_generation_hides_answers_and_rejects_malformed_model_output(adaptive_db) -> None:
    """Quiz generation validates provider output, hides answers pre-submission, and handles errors safely."""
    user_id = str(uuid4())

    # 1. Malformed quiz output (invalid answer not in options) handled cleanly
    invalid_quiz = {
        "title": "Broken Quiz",
        "questions": [
            {
                "question_type": "mcq",
                "question_text": "What is 2 + 2 in Java?",
                "options": ["1", "2", "3", "4"],
                "correct_answer": "5",
                "explanation": "Invalid on purpose.",
                "difficulty": "beginner",
                "topic": "Java Basics",
            }
        ],
    }
    # Verify Pydantic validator rejects invalid correct_answer directly
    with pytest.raises(Exception):
        GeneratedQuizModelOutput.model_validate(invalid_quiz)

    # Verify AIInvalidResponseError maps cleanly to HTTP 502
    app.dependency_overrides[get_ai_provider] = lambda: ScriptedAdaptiveAIProvider(
        [AIInvalidResponseError("Malformed quiz output")]
    )
    with TestClient(app) as client:
        err_resp = client.post(
            "/api/learning/quiz/generate",
            headers={"X-User-Id": user_id},
            json={"topic": "Java Basics", "difficulty": "beginner", "num_questions": 3},
        )
    assert err_resp.status_code == 502

    # 2. Valid quiz generation hides correct_answer and explanation
    app.dependency_overrides[get_ai_provider] = lambda: ScriptedAdaptiveAIProvider(
        [_sample_quiz_payload("Java Basics", "beginner", 3)]
    )
    with TestClient(app) as client:
        resp = client.post(
            "/api/learning/quiz/generate",
            headers={"X-User-Id": user_id},
            json={"topic": "Java Basics", "difficulty": "beginner", "num_questions": 3},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_questions"] == 3
    for q in body["questions"]:
        assert "correct_answer" not in q
        assert "explanation" not in q
        assert len(q["options"]) == 4


def test_quiz_evaluation_isolation_and_deterministic_scoring(adaptive_db) -> None:
    """Backend calculates score deterministically, enforces quiz ownership, and updates topic stats."""
    user_a = str(uuid4())
    user_b = str(uuid4())

    app.dependency_overrides[get_ai_provider] = lambda: ScriptedAdaptiveAIProvider(
        [_sample_quiz_payload("String Manipulation", "intermediate", 4)]
    )

    with TestClient(app) as client:
        gen_resp = client.post(
            "/api/learning/quiz/generate",
            headers={"X-User-Id": user_a},
            json={"topic": "String Manipulation", "difficulty": "intermediate", "num_questions": 4},
        )
        assert gen_resp.status_code == 200
        quiz_data = gen_resp.json()
        quiz_id = quiz_data["quiz_id"]
        questions = quiz_data["questions"]

        # User B cannot submit User A's quiz
        other_submit = client.post(
            f"/api/learning/quiz/{quiz_id}/submit",
            headers={"X-User-Id": user_b},
            json={
                "answers": [
                    {"question_id": q["id"], "selected_answer": q["options"][0]}
                    for q in questions
                ]
            },
        )
        assert other_submit.status_code == 404

        # User A answers 1 right, 3 wrong -> 25% accuracy -> weak topic
        answers = []
        for idx, q in enumerate(questions):
            chosen = q["options"][0] if idx == 0 else q["options"][1]
            answers.append({"question_id": q["id"], "selected_answer": chosen, "time_taken": 15})

        submit_resp = client.post(
            f"/api/learning/quiz/{quiz_id}/submit",
            headers={"X-User-Id": user_a},
            json={"answers": answers, "time_taken": 60},
        )
        assert submit_resp.status_code == 200
        res = submit_resp.json()
        assert res["score"] == 1
        assert res["total_questions"] == 4
        assert res["percentage"] == 25.0
        assert "String Manipulation" in res["weak_topics_identified"]
        assert len(res["question_results"]) == 4
        assert res["question_results"][0]["is_correct"] is True
        assert res["question_results"][1]["is_correct"] is False

        # Performance endpoint reflects exact deterministic stats for User A and empty for User B
        perf_a = client.get("/api/learning/performance", headers={"X-User-Id": user_a}).json()
        assert perf_a["overall_accuracy"] == 25.0
        assert perf_a["weak_topics"][0]["topic"] == "String Manipulation"

        topic_detail = client.get(
            "/api/learning/performance/String Manipulation",
            headers={"X-User-Id": user_a},
        )
        assert topic_detail.status_code == 200
        assert topic_detail.json()["classification"] == "weak"

        perf_b = client.get("/api/learning/performance", headers={"X-User-Id": user_b}).json()
        assert perf_b["total_quizzes_taken"] == 0
        assert perf_b["all_topics"] == []


def test_five_session_adaptive_learning_journey(adaptive_db) -> None:
    """
    Full 5-session demo scenario verifying:
    Session 1: Initial roadmap + initial Java Basics quiz (strong)
    Session 2: Poor String Manipulation score -> flagged weak + beginner recommendation
    Session 3: Repeated 'too difficult' feedback -> reduces difficulty + updates strategy
    Session 4: Improved String Manipulation score -> positive trend + mastery update
    Session 5: New placement plan adapts from Session 1 using memories, scores, and feedback
    """
    user_id = str(uuid4())

    scripted_provider = ScriptedAdaptiveAIProvider(
        [
            # Session 1 Chat: GoalAnalyzer -> Roadmap -> MemoryExtractor
            {
                "intent": "roadmap_generation",
                "is_placement_goal": True,
                "has_sufficient_information": True,
                "missing_fields": [],
                "collected_information": {
                    "career_objective": "Java Developer placements",
                    "target_role": "Java Developer",
                    "programming_language": "Java",
                    "skill_level": "intermediate",
                    "daily_study_hours": 3.0,
                },
            },
            _sample_roadmap_payload(
                "Initial Java Placement Plan",
                "Java Developer",
                "intermediate",
                "Balanced initial roadmap starting with Java Basics and OOPS.",
                "Java Basics & OOPS Overview",
            ),
            {
                "memories": [
                    {
                        "category": "career_goal",
                        "memory_key": "target_role",
                        "memory_value": "Preparing for Java Developer placements",
                        "confidence": 0.95,
                        "source": "explicit_user_statement",
                    }
                ]
            },
            # Session 1 Quiz: Java Basics (4 questions)
            _sample_quiz_payload("Java Basics", "intermediate", 4),
            # Session 2 Quiz: String Manipulation (4 questions)
            _sample_quiz_payload("String Manipulation", "intermediate", 4),
            # Session 4 Quiz: String Manipulation (auto-difficulty -> should now be beginner!)
            _sample_quiz_payload("String Manipulation", "beginner", 4),
            # Session 5 Adaptive Plan Generation
            _sample_roadmap_payload(
                "Adaptive Java & String Mastery Plan",
                "Java Developer",
                "beginner",
                "Adapted roadmap: condensed Java Basics (90%+ mastery) and prioritized String Manipulation fundamentals per quiz scores and difficulty feedback.",
                "String Manipulation Fundamentals",
            ),
        ]
    )
    app.dependency_overrides[get_ai_provider] = lambda: scripted_provider

    with TestClient(app) as client:
        # SESSION 1: Initial roadmap & strong Java Basics quiz (4/4 = 100%)
        s1_chat = client.post(
            "/api/chat/message",
            headers={"X-User-Id": user_id},
            json={"message": "I am preparing for Java Developer placements, intermediate level, 3 hours/day."},
        )
        assert s1_chat.status_code == 200
        s1_roadmap_title = s1_chat.json()["roadmap"]["roadmap_title"]
        assert s1_roadmap_title == "Initial Java Placement Plan"

        q1 = client.post(
            "/api/learning/quiz/generate",
            headers={"X-User-Id": user_id},
            json={"topic": "Java Basics", "difficulty": "intermediate", "num_questions": 4},
        ).json()
        q1_sub = client.post(
            f"/api/learning/quiz/{q1['quiz_id']}/submit",
            headers={"X-User-Id": user_id},
            json={
                "answers": [
                    {"question_id": q["id"], "selected_answer": q["options"][0]}
                    for q in q1["questions"]
                ]
            },
        ).json()
        assert q1_sub["percentage"] == 100.0

        # SESSION 2: Poor performance in String Manipulation (1/4 = 25%)
        q2 = client.post(
            "/api/learning/quiz/generate",
            headers={"X-User-Id": user_id},
            json={"topic": "String Manipulation", "difficulty": "intermediate", "num_questions": 4},
        ).json()
        q2_sub = client.post(
            f"/api/learning/quiz/{q2['quiz_id']}/submit",
            headers={"X-User-Id": user_id},
            json={
                "answers": [
                    {
                        "question_id": q["id"],
                        "selected_answer": q["options"][0] if idx == 0 else q["options"][1],
                    }
                    for idx, q in enumerate(q2["questions"])
                ]
            },
        ).json()
        assert q2_sub["percentage"] == 25.0
        assert "String Manipulation" in q2_sub["weak_topics_identified"]

        recs_s2 = client.get("/api/learning/recommendations", headers={"X-User-Id": user_id}).json()
        assert any(t["topic"] == "Java Basics" for t in recs_s2["strong_topics"])
        assert any(t["topic"] == "String Manipulation" for t in recs_s2["weak_topics"])

        # SESSION 3: Student submits repeated feedback that questions are too difficult
        fb1 = client.post(
            "/api/learning/feedback",
            headers={"X-User-Id": user_id},
            json={
                "topic": "String Manipulation",
                "category": "difficulty",
                "feedback": "The questions are too difficult. Please give me simpler practical questions.",
                "difficulty_rating": "too_difficult",
                "confidence_rating": 2,
            },
        )
        assert fb1.status_code == 200
        fb2 = client.post(
            "/api/learning/feedback",
            headers={"X-User-Id": user_id},
            json={
                "topic": "String Manipulation",
                "category": "learning_style",
                "feedback": "Still too hard, need beginner practical string drills.",
                "difficulty_rating": "too_difficult",
                "confidence_rating": 2,
            },
        )
        assert fb2.status_code == 200
        assert fb2.json()["recommended_difficulty"] == "beginner"

        # SESSION 4: Auto-difficulty quiz generates beginner questions; student improves (4/4 = 100%)
        q3 = client.post(
            "/api/learning/quiz/generate",
            headers={"X-User-Id": user_id},
            json={"topic": "String Manipulation", "difficulty": "auto", "num_questions": 4},
        ).json()
        assert q3["difficulty"] == "beginner"

        q3_sub = client.post(
            f"/api/learning/quiz/{q3['quiz_id']}/submit",
            headers={"X-User-Id": user_id},
            json={
                "answers": [
                    {"question_id": q["id"], "selected_answer": q["options"][0]}
                    for q in q3["questions"]
                ]
            },
        ).json()
        assert q3_sub["percentage"] == 100.0

        perf_s4 = client.get("/api/learning/performance", headers={"X-User-Id": user_id}).json()
        assert any(t["topic"] == "String Manipulation" for t in perf_s4["improving_topics"])

        # Activities generated by adaptive engine can be retrieved and completed
        acts = client.get("/api/learning/activities", headers={"X-User-Id": user_id}).json()
        assert acts["total"] >= 1
        pending_act = next((a for a in acts["activities"] if a["status"] == "pending"), None)
        if pending_act:
            comp = client.post(
                f"/api/learning/activities/{pending_act['id']}/complete",
                headers={"X-User-Id": user_id},
                json={"time_spent": 25},
            )
            assert comp.status_code == 200
            assert comp.json()["activity"]["status"] == "completed"

        # SESSION 5: Generate updated adaptive roadmap -> prompt receives memories, performance, feedback, and previous plan
        adapt_resp = client.post(
            "/api/learning/plan/adapt",
            headers={"X-User-Id": user_id},
            json={
                "goal": "Give me a new placement preparation plan",
                "preserved_completed_tasks": ["Java Basics & OOPS Overview"],
            },
        )
        assert adapt_resp.status_code == 200
        adapt_body = adapt_resp.json()
        assert adapt_body["roadmap"]["roadmap_title"] != s1_roadmap_title
        assert adapt_body["previous_roadmap_title"] == s1_roadmap_title
        assert "Java Basics & OOPS Overview" in adapt_body["preserved_completed_tasks"]
        assert len(adapt_body["adaptation_reasons"]) >= 1

        # Verify the PlanningEngine prompt received real SQLite metrics, feedback, and memory
        s5_prompt = scripted_provider.calls[-1]["prompt"]
        assert "Adaptive Learning Performance" in s5_prompt
        assert "Java Basics (100%)" in s5_prompt
        assert "String Manipulation" in s5_prompt
        assert "too_difficult" in s5_prompt
        assert "Initial Java Placement Plan" in s5_prompt

        # Verify Milestone 4 memory sync stored meaningful learning insights without breaking user scope
        mem_list = client.get("/api/memory", headers={"X-User-Id": user_id}).json()
        keys = {m["memory_key"] for m in mem_list["memories"]}
        assert "target_role" in keys
        assert "adaptive_strong_topics" in keys


def test_hackathon_demo_seed_and_selective_reset(adaptive_db) -> None:
    """Demo seed loads Sessions 1-4 via real logic and reset preserves unrelated user memories."""
    user_id = str(uuid4())

    # Pre-seed an unrelated personal memory that must survive demo reset
    with adaptive_db() as session:
        MemoryService(session).create_memory(
            user_id,
            category="preferences",
            memory_key="custom_personal_note",
            memory_value="Prefers morning revision before college lectures",
            confidence=0.95,
            source="explicit_user_statement",
        )

    with TestClient(app) as client:
        seed_resp = client.post("/api/learning/demo/seed", headers={"X-User-Id": user_id})
        assert seed_resp.status_code == 200
        seed_body = seed_resp.json()
        assert seed_body["recommended_difficulty"] == "beginner"
        assert "Java Basics" in seed_body["strong_topics"]
        assert "String Manipulation" in seed_body["weak_topics"]
        assert "String Manipulation" in seed_body["improving_topics"]

        perf = client.get("/api/learning/performance", headers={"X-User-Id": user_id}).json()
        assert perf["total_quizzes_taken"] == 4

        reset_resp = client.post("/api/learning/demo/reset", headers={"X-User-Id": user_id})
        assert reset_resp.status_code == 200

        # Demo quizzes are gone, but unrelated personal memory survived!
        perf_after = client.get("/api/learning/performance", headers={"X-User-Id": user_id}).json()
        assert perf_after["total_quizzes_taken"] == 0

        mem_after = client.get("/api/memory", headers={"X-User-Id": user_id}).json()
        assert mem_after["total"] == 1
        assert mem_after["memories"][0]["memory_key"] == "custom_personal_note"
