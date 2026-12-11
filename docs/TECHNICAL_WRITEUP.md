# PrepMate AI – Technical Write-Up

## 1. Project Title
**PrepMate AI – Adaptive AI Placement Preparation Sidekick**

## 2. Problem Statement
Technical placement preparation requires mastering programming fundamentals, data structures and algorithms (DSA), databases/SQL, quantitative aptitude, and interview communication—under strict timelines. Existing tools fail to bridge personalized planning, multi-session memory, objective assessment, and continuous adaptation into one cohesive workflow.

## 3. Existing Problem
Students typically rely on static roadmaps or stateless general-purpose chatbots:
- Static roadmaps do not adapt when a student excels in one topic (`Java Basics`) but struggles in another (`String Manipulation`).
- Generic chatbots forget goals, weaknesses, and learning preferences between conversations and invent ungrounded encouragement rather than evaluating real quiz data.
- Self-evaluation lacks structured feedback loops linking perceived difficulty to actual study adjustments.

## 4. Proposed Solution
PrepMate AI combines a stateful Groq-powered placement agent, a user-scoped SQLite long-term memory layer, backend-scored adaptive quizzes, deterministic performance analytics, and feedback-driven roadmap adaptation inside a modern React + FastAPI SaaS platform.

## 5. Project Objectives
1. Understand student career goals and ask targeted clarification questions before planning.
2. Generate phased, task-level placement preparation roadmaps.
3. Persist durable student facts, strengths, weaknesses, and preferences across separate conversations.
4. Evaluate practice quizzes deterministically on the backend and track topic mastery over time.
5. Adapt difficulty, recommended practice, and future roadmaps based on real performance and explicit feedback.

## 6. Target Users
- Undergraduate and graduate Computer Science / Engineering students preparing for campus and off-campus software engineering placements.
- Early-career developers seeking structured, self-paced interview readiness across Java/backend, DSA, SQL, and aptitude.

## 7. Main Features
- **AI Assistant (`/assistant`):** Goal analysis, single-question clarification with quick-reply chips, structured roadmap generation, and session context tracking.
- **Practice Quiz (`/quiz`):** Adaptive topic quizzes (`mcq`, `programming_concept`, `output_prediction`, `debugging`, `aptitude`, `mixed`) with hidden answers pre-submission and detailed explanations post-submission.
- **My Memory (`/memory`):** Transparent management of extracted long-term memories across 8 categories with editing, deletion, and learning profile summaries.
- **Learning Plans (`/learning-plans`):** Phased roadmap timeline, subject/status filters, task completion tracking, and one-click roadmap adaptation preserving completed tasks.
- **My Progress & Dashboard (`/progress`, `/dashboard`):** Topic accuracy breakdowns, improving/declining trend detection, quiz score history, adaptive insights (`Observed / Learned / Changed / Why`), and student feedback submission.
- **Profile & Settings (`/profile`, `/settings`):** Local student preferences, Light/Dark themes, and repeatable Hackathon Demo data seed/reset controls.

## 8. System Architecture
PrepMate AI follows a modular client-server architecture: React + Vite communicates over REST JSON (`X-User-Id` UUID header) with FastAPI, which orchestrates Pydantic validation, `PlacementAgent`, the centralized `AIProvider` (official Groq SDK), `MemoryService`, `QuizEvaluationService`, `PerformanceAnalyzer`, `AdaptiveLearningEngine`, and SQLAlchemy ORM backed by SQLite. (See [ARCHITECTURE.md](./ARCHITECTURE.md) for the full Mermaid diagram.)

## 9. Technology Stack
- **Frontend:** React 19, Vite 6, JavaScript, HTML5, CSS3 (modular CSS files), React Router DOM, React Icons.
- **Backend:** Python 3.11+ (3.12+ compatible), FastAPI, Pydantic / Pydantic Settings, SQLAlchemy, Uvicorn.
- **Database:** SQLite (`PRAGMA foreign_keys=ON`).
- **AI Integration:** Official Groq Python SDK (`groq==1.7.0`) with configurable `AI_PROVIDER`, `GROQ_API_KEY`, and `GROQ_MODEL` (example: `openai/gpt-oss-20b`).
- **Testing:** `pytest`, `httpx` (`TestClient`), temporary SQLite databases, mocked provider test doubles. These tests do not establish live API connectivity.

## 10. AI Agent Architecture
Unlike a single-prompt wrapper, `PlacementAgent` coordinates specialized modules:
- **`GoalAnalyzer`:** Extracts and merges `target_role`, `programming_language`, `skill_level`, `daily_study_hours`, and `target_date` across history and long-term memory.
- **`ClarificationEngine`:** Requests one missing piece of information at a time with clickable `suggested_actions`.
- **`PlanningEngine` & `TaskGenerator`:** Produces phased roadmaps and normalizes sequential `task_id`s, priorities, and difficulties.

## 11. Long-Term Memory Architecture
- **`MemoryExtractor`:** Runs non-blocking in a FastAPI `BackgroundTask` after chat responses to extract durable facts into 8 categories (`career_goal`, `skills`, `strengths`, `weaknesses`, `preferences`, `study_habits`, `feedback`, `learning_history`).
- **`MemoryValidationService`:** Validates category, snake_case key, length, confidence (`>= 0.45`), blocks credentials/XSS/prompt-injection phrases, deduplicates, and protects `user_edited` or high-confidence (`>= 0.85`) records.
- **`MemoryRetriever`:** Scores and returns up to `12` relevant user-scoped memories per query so Session 2+ conversations remember Session 1 context.

## 12. Adaptive Learning Architecture
- **`PerformanceAnalyzer`:** Deterministically computes overall accuracy, task completion rate, time spent, strong/weak/moderate/provisional topic classifications, and improving/declining trends (`>= 3` questions or `>= 2` attempts evidence guard).
- **`AdaptiveLearningEngine`:** Applies configurable thresholds (`< 40%` weak/step down, `40–69%` guided, `70–84%` intermediate/gradual step up on positive trend, `>= 85%` strong/step up) combined with repeated student feedback (`>= 2` reports) to prevent single-attempt whiplash.
- **`AdaptiveRecommendationService`:** Exposes `Observed / Learned / Changed / Why` explanations, manages `LearningActivity` items, and feeds historical metrics + previous `LearningPlanSnapshot` into `PlanningEngine`.

## 13. Database Architecture
SQLite tables managed via SQLAlchemy ORM (`PRAGMA foreign_keys=ON` and additive `apply_safe_migrations()`):
- **Conversations:** `conversations` (`user_id` scoped), `chat_messages`
- **Memory:** `user_profiles`, `user_memories`, `memory_feedback`
- **Adaptive Learning:** `quizzes`, `quiz_questions`, `quiz_attempts`, `quiz_answers`, `topic_performances`, `learning_feedback`, `learning_activities`, `learning_plan_snapshots`

## 14. API Architecture
RESTful JSON endpoints grouped under `/api/health`, `/api/chat/*`, `/api/planning/*`, `/api/memory/*`, and `/api/learning/*`, all validated with Pydantic schemas and scoped via `X-User-Id` UUID validation.

## 15. Differentiating Capabilities

### A. Contextual AI Agent
Instead of immediately emitting generic advice for `"I want to prepare for placements"`, `PlacementAgent` detects missing parameters and asks one focused clarification question at a time.

### B. Long-Term Memory
Extracted facts persist in `user_memories` and `user_profiles` scoped to `user_id`, enabling brand-new `conversation_id` sessions to recall prior roles, weaknesses, and preferences.

### C. Adaptive Learning
All quiz scores and topic trends are computed deterministically on the backend; weak topics automatically generate targeted practice activities and shift recommended difficulty.

### D. Feedback-Driven Behaviour
Repeated feedback (`too_difficult`, `too_easy`, learning style preferences) combines with empirical quiz accuracy to adjust difficulty gradually and update future prompts.

### E. Cross-Session Personalisation
In Session 5, requesting a new preparation plan injects stored memories, historical topic scores, feedback, and the previous roadmap snapshot into `PlanningEngine`—producing a measurably different plan tailored to the student's journey.

## 16. Privacy and Security
- Strict `user_id` UUID scoping across all conversation, memory, quiz, feedback, and activity queries (`404` on cross-user access).
- Untrusted-input XML delimiter framing (`<untrusted_user_message>`, `<stored_student_memory>`) in LLM prompts.
- Credential/API-key/script filtering in `MemoryValidationService`; `GROQ_API_KEY` is held only in the backend environment and is never logged or sent to the frontend.
- `DEBUG=False` and Swagger disabled automatically when `APP_ENV=production`; `409 Conflict` prevents duplicate quiz submissions.

## 17. Testing and Validation
- Backend tests use isolated temporary SQLite databases and mocked provider responses (covering API contracts, user isolation, prompt/input validation, adaptive boundaries `0%–100%`, FK cascades, safe migrations, and multi-session journeys).
- Frontend production build (`npm run build`) and HTTP `200` checks across all 9 routes pass cleanly.

## 18. Limitations & Future Enhancements
**Current Limitations:**
- Anonymous `localStorage` UUIDs (`X-User-Id`) instead of full user authentication.
- Live Groq generation requires an external `GROQ_API_KEY`, model access, and network access. The migration's automated tests mock provider calls; live Groq connectivity has not been verified.
- Interactive headless browser UI tests were not run in this environment.

**Future Enhancements (Beyond Milestone 7):**
- JWT/OAuth user authentication and cloud database (PostgreSQL) support.
- Real-time code execution sandbox for live coding challenges.
- Spaced-repetition calendar reminders and automated CI/CD Playwright browser tests.

## 19. Conclusion
PrepMate AI demonstrates how combining structured LLM orchestration (Groq SDK with Pydantic validation), validated long-term memory, and deterministic adaptive analytics transforms an AI chatbot into a reliable, personalized placement preparation sidekick.
