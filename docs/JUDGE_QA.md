# PrepMate AI – Judge Questions & Answers (26 Q&As)

### 1. What problem does PrepMate AI solve?
Students preparing for technical placements often waste time with static study plans or generic chatbots that forget their progress and weaknesses between sessions. PrepMate AI unifies personalized planning, cross-session memory, objective quiz evaluation, and adaptive difficulty tuning in one workspace.

### 2. Why is PrepMate AI different from a standard chatbot?
A standard chatbot responds only to the current chat window and invents generic advice. PrepMate AI maintains structured long-term memory across separate conversations, evaluates quizzes deterministically on the backend, tracks topic-level trends, and alters future plans based on real scores and feedback.

### 3. What makes it an "AI sidekick" rather than a Q&A tool?
It collaborates through a multi-step lifecycle: clarifying missing goals, breaking roadmaps into actionable tasks, diagnosing weaknesses via quizzes, listening to difficulty feedback, and proactively updating the study strategy over time.

### 4. How does the AI agent work under the hood?
`PlacementAgent` coordinates four specialized modules: `GoalAnalyzer` (extracts role, language, skill level, and hours), `ClarificationEngine` (asks one focused question when essential info is missing), `PlanningEngine` (builds phased roadmaps), and `TaskGenerator` (normalizes task IDs, durations, and priorities).

### 5. Why did you choose Groq and the official Python SDK?
The centralized provider uses Groq's official Python SDK and a configurable `GROQ_MODEL` (the example is `openai/gpt-oss-20b`). JSON-mode responses are validated locally against Pydantic schemas for agent decisions, quizzes, memories, and roadmaps. Model access and account quotas depend on the Groq account and should be confirmed before a live demo.

### 6. How do you prevent hardcoded model names or vendor lock-in inside routes?
All provider communication is isolated inside `AIProvider` (`backend/app/services/ai_provider.py`), which reads `AI_PROVIDER`, `GROQ_API_KEY`, `GROQ_MODEL`, and the generic generation/timeout settings from Pydantic `Settings` (`backend/.env`). FastAPI routes never call the SDK directly.

### 7. How is long-term memory implemented?
Long-term memory uses three SQLite tables (`user_profiles`, `user_memories`, `memory_feedback`). After each chat turn, a non-blocking FastAPI `BackgroundTask` runs `MemoryExtractor` to extract structured facts into 8 categories (`career_goal`, `skills`, `strengths`, `weaknesses`, `preferences`, `study_habits`, `feedback`, `learning_history`).

### 8. How does memory extraction avoid slowing down the chat response?
`AIResponseService` schedules `MemoryExtractor.extract_and_store()` as a FastAPI `BackgroundTask` using an isolated SQLAlchemy session, and wraps extraction in safe exception handling so extraction failures never block or crash the student's response.

### 9. How is memory retrieved without flooding the LLM prompt?
`MemoryRetriever` queries only memories belonging to the current `user_id`, ranks them by category priority (`career_goal`, `weaknesses`, `preferences`, etc.), keyword overlap with the user's query, and confidence score, and caps retrieval at `max_memories=12`.

### 10. How do you prevent duplicate or hallucinated memories?
`MemoryValidationService` enforces category checks, snake_case key normalization, length limits (`3–500` chars), minimum automated confidence (`>= 0.45`), and unique constraints `(user_id, memory_key)`. It also blocks lower-confidence automated extractions from overwriting `user_edited` or high-confidence (`>= 0.85`) memories.

### 11. How does the application learn from student feedback?
Students submit feedback via `POST /api/learning/feedback` with category, perceived difficulty (`too_difficult`, `just_right`, `too_easy`), and confidence rating (`1–5`). `AdaptiveRecommendationService` stores the record, syncs durable preferences to `UserMemory`, and re-runs `AdaptiveLearningEngine`.

### 12. Does a single feedback submission immediately change difficulty?
No. To prevent erratic swings, `AdaptiveLearningEngine` checks `ADAPTIVE_FEEDBACK_THRESHOLD` (default `2` repeated reports) alongside empirical quiz accuracy before stepping difficulty up or down, and always moves one difficulty tier at a time.

### 13. How is student performance calculated?
`PerformanceAnalyzer` calculates all numbers deterministically from `QuizAttempt`, `QuizAnswer`, `TopicPerformance`, and `LearningActivity` SQLite rows—computing overall accuracy, time spent, task completion rate, and topic `trend_delta` (`recent_score - previous_score`). The LLM does not invent performance numbers.

### 14. How does the difficulty adjustment rule work?
Using configurable thresholds in `Settings`: accuracy `< 40%` flags the topic as weak and steps difficulty down; `40%–69%` maintains guided practice; `70%–84%` recommends intermediate practice (stepping up only with a strong improving trend); and `>= 85%` marks the topic strong and recommends advanced challenges or revision.

### 15. How do you prevent a single lucky or unlucky question from misclassifying a topic?
`PerformanceAnalyzer` requires minimum evidence (`ADAPTIVE_MIN_EVIDENCE_QUESTIONS = 3` or `total_attempts >= 2`). Topics below that threshold are classified as `"provisional"` and do not trigger premature difficulty changes.

### 16. How are adaptive roadmaps generated without losing past progress?
`POST /api/learning/plan/adapt` (and chat planning when adaptive history exists) passes `MemoryRetriever` context, `AdaptiveLearningEngine.build_adaptive_context_text()`, the previous `LearningPlanSnapshot`, and `preserved_completed_tasks` into `PlanningEngine`. Completed tasks remain preserved on the frontend, and a new snapshot records `change_summary` and `adaptation_reasons`.

### 17. How do you prevent fabricated or tampered quiz scores?
`QuizPublicResponse` omits `correct_answer` and `explanation` completely before submission. On `POST /api/learning/quiz/{quiz_id}/submit`, `QuizEvaluationService` verifies quiz ownership, blocks duplicate submissions (`409 Conflict`), and evaluates answers strictly on the backend against stored `QuizQuestion` rows.

### 18. How do you protect user data without full login yet?
The frontend generates and persists an anonymous UUID in `localStorage` (`prepmate_user_id`) and sends it via `X-User-Id`. The backend validates UUID format strictly on every request and scopes every conversation, memory, quiz, feedback, and activity query to `user_id`—returning `404` on cross-user access.

### 19. How do you defend against prompt injection and secret leaks?
Prompts wrap user inputs and stored memories inside `<untrusted_user_message>` and `<stored_student_memory>` tags with explicit system-level override rules. `MemoryValidationService` rejects API keys, private keys, `<script>` tags, and override phrases. `GROQ_API_KEY` stays strictly on the backend and is never logged or returned.

### 20. What happens when Groq is unavailable, slow, or hits rate limits?
`AIProvider` configures an SDK timeout and maps missing keys (`503`), timeouts/network errors (`503`), rate limits (`429`), auth failures (`502`), provider errors, and invalid JSON (`502`) to safe user-friendly messages. Meanwhile, deterministic quiz scoring, performance analytics, feedback storage, and memory CRUD continue working locally.

### 21. Why did you choose FastAPI?
FastAPI pairs seamlessly with Pydantic v2 for strict request/response validation, native OpenAPI schema generation (disabled automatically in `production`), `BackgroundTasks` for non-blocking memory extraction, and clean dependency injection for test overrides.

### 22. Why did you choose SQLite for this project?
SQLite provides zero-setup, file-based relational persistence with full SQLAlchemy ORM modeling, unique constraints, and `PRAGMA foreign_keys=ON` cascade integrity—ideal for a portable hackathon prototype while remaining cleanly migratable to PostgreSQL via `DATABASE_URL`.

### 23. How can this application scale beyond a hackathon?
Because all state lives in SQLAlchemy models and `user_id` is already UUID-scoped, scaling requires: (1) replacing the `X-User-Id` anonymous header with verified JWT/OAuth user IDs, (2) switching `DATABASE_URL` to PostgreSQL with Alembic migrations, and (3) offloading background memory extraction to a worker queue (Celery/ARQ).

### 24. What are the current limitations?
Authentication is currently anonymous UUID-based (`localStorage`); live external AI features require a valid `GROQ_API_KEY` and account/model access; automated tests mock provider responses rather than consuming live API quota; and frontend testing used production builds and route serving checks rather than headless browser automation.

### 25. How do you demonstrate learning across five sessions?
Using our repeatable Hackathon Demo (`POST /api/learning/demo/seed` or Settings UI): Session 1 sets a Java Developer goal with `90%` Java Basics and `25%` String Manipulation; Session 2 records `35%` String Manipulation (weakness confirmed); Session 3 submits `"too_difficult"` feedback (difficulty drops to `beginner`); Session 4 scores `75%` (marked `improving`); Session 5 requests a new plan in a new conversation and receives a roadmap reshaped around those stored memories, scores, and feedback.

### 26. How do you ensure database schema updates don't wipe user data?
`database/session.py` runs `Base.metadata.create_all()` followed by `apply_safe_migrations()`, which checks `inspect(engine)` and executes idempotent `ALTER TABLE ... ADD COLUMN` statements only for missing columns—preserving all existing SQLite rows.
