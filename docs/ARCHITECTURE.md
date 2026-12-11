# PrepMate AI – System Architecture

## 1. High-Level Architecture Diagram

```mermaid
flowchart TD
    UI["React + Vite Frontend<br/>(9 Routes, X-User-Id UUID, Modular CSS)"]
    API["FastAPI Backend<br/>(Pydantic Validation, CORS, Safe Error Handlers)"]
    AGENT["PlacementAgent<br/>(GoalAnalyzer, ClarificationEngine, PlanningEngine, TaskGenerator)"]
    LEARN["Learning & Evaluation APIs<br/>(QuizGenerator, QuizEvaluationService, AdaptiveRecommendationService)"]
    AI["AIProvider<br/>(Official Groq SDK, JSON Validation, Timeout & Error Mapping)"]
    ADAPT["Adaptive Engine & Analyzer<br/>(PerformanceAnalyzer, AdaptiveLearningEngine)"]
    MEM["Memory Manager<br/>(MemoryExtractor, MemoryRetriever, MemoryValidationService, MemoryService)"]
    DB[("SQLite Database<br/>(PRAGMA foreign_keys=ON, User-Scoped Tables)")]

    UI -->|"REST JSON + X-User-Id"| API
    API --> AGENT
    API --> LEARN
    AGENT --> AI
    LEARN --> AI
    LEARN --> ADAPT
    AGENT --> MEM
    ADAPT --> MEM
    MEM --> DB
    LEARN --> DB
```

---

## 2. Layer Responsibilities

| Layer | Modules | Responsibilities |
|---|---|---|
| **Frontend UI & Client** | `frontend/src/pages/*`, `components/*`, `services/httpClient.js`, `userIdentityService.js` | Renders Brilliant Azure light/dark SaaS interface; persists anonymous `X-User-Id` UUID in `localStorage`; enforces `35s` request timeouts and handles loading/empty/error states. |
| **API & Security Layer** | `backend/app/main.py`, `api/routes/*`, `utils/user_identity.py`, `schemas/*` | Validates UUID user headers, enforces strict Pydantic input schemas, hides OpenAPI docs and forces `DEBUG=False` in production, and maps exceptions to safe JSON responses without leaking credentials or stack traces. |
| **AI Agent Orchestration** | `agents/placement_agent.py`, `goal_analyzer.py`, `clarification_engine.py`, `planning_engine.py`, `task_generator.py` | Runs the stateful placement workflow: context retrieval → goal extraction → single-question clarification or adaptive roadmap generation → deterministic task ID normalization. |
| **AI Provider Integration** | `services/ai_provider.py`, `core/prompts.py` | Centralizes Groq SDK requests, text and JSON generation, Pydantic response validation, timeout handling, and safe auth/rate-limit/provider errors. Provider credentials remain backend-only. |
| **Long-Term Memory** | `agents/memory_extractor.py`, `memory_retriever.py`, `services/memory_validation_service.py`, `memory_service.py` | Extracts durable student facts through the configured AI provider, rejects credentials/XSS/injections, deduplicates & protects `user_edited`/high-confidence records, and ranks relevant memories per query. |
| **Adaptive Learning** | `agents/quiz_generator.py`, `performance_analyzer.py`, `adaptive_learning_engine.py`, `services/quiz_evaluation_service.py`, `adaptive_recommendation_service.py` | Generates quizzes (hiding answers pre-submission), scores attempts deterministically on the backend, computes topic accuracy/trends, applies configurable difficulty rules, integrates feedback, and adapts roadmaps. |
| **Persistence Layer** | `database/session.py`, `models/conversation.py`, `models/memory.py`, `models/learning.py` | Manages SQLite connections with `PRAGMA foreign_keys=ON`, additive column migrations (`apply_safe_migrations()`), cascade deletes, and user-scoped queries. |

---

## 3. Core Request Flows

### 1. Chat Flow (`POST /api/chat/message`)
1. Frontend attaches `X-User-Id` UUID and sends `{ user_id, conversation_id, message }`.
2. Route validates UUID (`resolve_optional_user_id`) and request body (`ChatMessageRequest`).
3. `AIResponseService` loads or creates the user-scoped `Conversation`, retrieves long-term memories (`MemoryRetriever`) + adaptive performance context (`AdaptiveLearningEngine.build_adaptive_context_text()`), and merges them with conversation context.
4. `PlacementAgent` calls `GoalAnalyzer`: if essential fields are missing, `ClarificationEngine` asks one targeted question; otherwise `PlanningEngine` + `TaskGenerator` generate a personalized roadmap (or `_answer_follow_up` answers a contextual query).
5. Turn and optional `LearningPlanSnapshot` are saved to SQLite; a non-blocking `BackgroundTask` schedules memory extraction before returning `ChatMessageResponse`.

### 2. Memory Extraction Flow (Post-Response Background Task)
1. `MemoryExtractor.extract_and_store()` synchronizes `UserProfile` and sends the exchange (wrapped in `<untrusted_user_message>`) plus existing memory snapshot to `AIProvider`.
2. `MemoryValidationService` validates category, snake_case key, length (`3–500`), confidence (`>= 0.45`), sensitive/injection patterns, duplicates, and contradiction protection (`user_edited` / high-confidence guard).
3. Validated entries are persisted in `user_memories`; failures are logged safely by exception class name without impacting the user's chat response.

### 3. Memory Retrieval Flow
1. `MemoryRetriever.retrieve()` fetches `UserProfile` and up to `100` `UserMemory` records for `user_id`.
2. Each memory is scored using category weights (`career_goal`, `weaknesses`, `preferences`, `skills`, etc.), query keyword overlap, and confidence.
3. The top `max_memories=12` items are formatted into `<stored_student_memory>` context alongside `CollectedInformation` seed fields.

### 4. Quiz Generation Flow (`POST /api/learning/quiz/generate`)
1. `QuizGenerator` resolves target difficulty (`AdaptiveLearningEngine.recommend_difficulty()` when `difficulty="auto"`), retrieves memory context and prior topic performance, and calls `AIProvider` with `GeneratedQuizModelOutput`.
2. Pydantic validates 4 distinct options and exact `correct_answer` match.
3. `Quiz` and `QuizQuestion` rows are stored in SQLite; `QuizPublicResponse` returns questions **without** `correct_answer` or `explanation`.

### 5. Quiz Evaluation Flow (`POST /api/learning/quiz/{quiz_id}/submit`)
1. `QuizEvaluationService` verifies quiz ownership (`Quiz.user_id == user_id`) and rejects duplicate submissions for the same `quiz_id` (`409 Conflict`).
2. `calculate_score()` evaluates each submitted answer against stored `QuizQuestion.correct_answer`.
3. `QuizAttempt`, `QuizAnswer`, `TopicPerformance` (`average_score`, `previous_score`, `recent_score`, `trend_delta`, `mastery_score`), and a completed `LearningActivity` are persisted.
4. `AdaptiveLearningEngine.update_learning_strategy()` generates recommended practice activities and syncs concise strength/weakness insights to `UserMemory`.

### 6. Adaptive Roadmap Generation Flow (`POST /api/learning/plan/adapt`)
1. `AdaptiveRecommendationService` gathers `UserProfile`, `MemoryRetriever` context, `AdaptiveLearningEngine.build_adaptive_context_text()`, previous `LearningPlanSnapshot`, and `preserved_completed_tasks`.
2. `PlanningEngine` runs with `ADAPTIVE_ROADMAP_INSTRUCTION` to prioritize weak/feedback-flagged topics and condense mastered topics (`>= 85%`).
3. A new `LearningPlanSnapshot` is saved and `AdaptivePlanResponse` returns the updated roadmap plus `change_summary` and `adaptation_reasons`.
