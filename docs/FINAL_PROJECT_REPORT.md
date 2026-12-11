# PrepMate AI – Final Project Report

## 1. Project Overview
**PrepMate AI – Adaptive AI Placement Preparation Sidekick** is a full-stack AI web application designed to help students prepare for technical interviews through goal-driven conversations, cross-session long-term memory, backend-evaluated practice quizzes, deterministic performance analytics, and adaptive study roadmaps.

## 2. Problem Statement
Placement preparation is fragmented across static checklists, disconnected coding platforms, and stateless AI chats that neither track quiz mastery nor adapt when a student struggles or gives feedback.

## 3. Proposed Solution
PrepMate AI integrates a stateful Groq-powered placement agent with persistent user-scoped memory, deterministic backend quiz scoring, student feedback loops, and an adaptive learning engine inside a responsive Brilliant Azure React + FastAPI application.

## 4. Implemented Features & Verification Matrix

| Capability | Status |
|---|---|
| React + Vite SaaS UI (9 routes, Light/Dark themes, responsive CSS) | **Implemented and tested** (build + route serving verified; manual browser visual check pending) |
| FastAPI backend, Pydantic validation, SQLite + `PRAGMA foreign_keys=ON` | **Implemented and tested** (`pytest` + live Uvicorn verification) |
| Stateful `PlacementAgent` (`GoalAnalyzer`, `ClarificationEngine`, `PlanningEngine`, `TaskGenerator`) | **Implemented and tested** (automated tests use mocked provider responses; live Groq calls require valid account credentials and model access) |
| `AIProvider` (`groq==1.7.0`, configured timeout, safe errors) | **Implemented; live external connectivity not verified** (JSON, timeout, and error paths tested with mocked client) |
| Long-Term Memory (`MemoryExtractor`, `MemoryRetriever`, `MemoryValidationService`, `MemoryService`, `/memory` UI) | **Implemented and tested** (CRUD, isolation, cross-conversation recall, validation tested) |
| Adaptive Learning (`QuizGenerator`, `QuizEvaluationService`, `PerformanceAnalyzer`, `AdaptiveLearningEngine`, `/quiz` UI) | **Implemented and tested** (backend scoring, 0%–100% boundaries, feedback adaptation, 5-session & 14-step E2E tested) |
| Repeatable Hackathon Demo Seed & Reset (`/api/learning/demo/seed`, `/api/learning/demo/reset`) | **Implemented and tested** |
| Password / OAuth Authentication & Cloud Deployment | **Not implemented** (deferred beyond Milestone 7; uses persistent anonymous `X-User-Id` UUID) |
| Headless Browser Automated E2E / Visual Screenshot Suite | **Not implemented** |

## 5. Architecture
Modular layered architecture separating the React + Vite frontend (`httpClient.js`, `userIdentityService.js`, 9 pages) from FastAPI routers (`/api/health`, `/api/chat`, `/api/planning`, `/api/memory`, `/api/learning`), AI agents, deterministic services, `AIProvider`, and SQLAlchemy/SQLite persistence. (See [ARCHITECTURE.md](./ARCHITECTURE.md).)

## 6. Technology Stack
- **Frontend:** React 19, Vite 6, JavaScript, HTML5, CSS3 (separate CSS files, no Tailwind CSS), React Router DOM, React Icons.
- **Backend:** Python 3.11.9 (3.12+ compatible), FastAPI 0.115.12, Pydantic 2.14.4, SQLAlchemy 2.0.40, Uvicorn 0.34.2.
- **AI SDK:** `groq==1.7.0` (`AI_PROVIDER=groq`, `GROQ_MODEL=openai/gpt-oss-20b` configurable via `.env`).
- **Database:** SQLite (`prepmate.db`).

## 7. AI Agent Workflow
User message + `X-User-Id` → conversation retrieval + memory retrieval + adaptive context → `GoalAnalyzer` → missing info? `ClarificationEngine` (1 question) : `PlanningEngine` + `TaskGenerator` (or `_answer_follow_up`) → persist turn & `LearningPlanSnapshot` → background `MemoryExtractor`.

## 8. Memory Workflow
Post-response background extraction (`MemoryExtractor`) → validation & credential/injection filtering (`MemoryValidationService`) → deduplication & `user_edited` protection → SQLite storage (`user_memories`, `user_profiles`, `memory_feedback`) → ranked relevance retrieval (`MemoryRetriever`, max 12 items) in future conversations.

## 9. Adaptive Learning Workflow
`QuizGenerator` (answers hidden pre-submit) → `QuizEvaluationService` (backend scoring, `409` duplicate block) → `PerformanceAnalyzer` (strong/weak/improving/declining with minimum evidence guards) → `AdaptiveLearningEngine` (configurable thresholds + repeated feedback rules) → `LearningActivity` creation + `UserMemory` summary sync + `AdaptiveRecommendationService` roadmap adaptation.

## 10. Security
- Strict UUID `X-User-Id` scoping across every database query (`404` on cross-user access).
- `<untrusted_user_message>`, `<untrusted_history>`, and `<stored_student_memory>` prompt framing.
- Sensitive pattern filtering (API keys, private keys, `<script>`, override phrases).
- `APP_ENV=production` disables `DEBUG` and OpenAPI `/docs`; `.env` and `*.db` excluded via `.gitignore`.

## 11. Testing
- **Backend (`pytest -v`):** Automated tests execute against isolated temporary SQLite databases and mocked AI-provider clients (no API quota consumed and no claim of live connectivity).
- **Frontend (`npm run build`):** Production bundle compiled cleanly; all 9 routes verified returning `HTTP 200` in `vite preview`.

## 12. Demonstration Results
The 5-session and 14-step simulated student journeys passed end-to-end in automated tests, proving Session 5 adapts roadmaps using stored Session 1–4 memories, quiz scores (`Java Basics 90%`, `String Manipulation 25% -> 35% -> 75%`), and `"too_difficult"` feedback while preserving completed tasks.

## 13. Limitations
- Live external LLM generation requires a valid `GROQ_API_KEY`, model access, and available account quota in `backend/.env`; live connectivity has not been verified.
- Uses anonymous `localStorage` UUIDs rather than full login authentication.
- Visual viewport inspection across mobile/desktop screen sizes requires manual browser testing.

## 14. Future Scope
- JWT/OAuth2 user accounts and PostgreSQL migration.
- Live code execution sandbox for coding challenges.
- Automated Playwright browser E2E suite and spaced-repetition reminders.

## 15. Conclusion
PrepMate AI delivers a tested, security-hardened adaptive placement preparation platform. Live AI behavior should be described as unverified until a real Groq API request succeeds.
