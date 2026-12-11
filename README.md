# PrepMate AI – Adaptive AI Placement Preparation Sidekick

PrepMate AI is a full-stack AI-powered placement preparation sidekick that helps students prepare for technical interviews through goal-clarifying AI conversations, persistent long-term memory, backend-evaluated practice quizzes, deterministic performance analytics, and adaptive study roadmaps.

---

## Problem Statement

Students preparing for technical placements often rely on static study sheets or stateless AI chatbots that reset context every conversation, ignore real quiz performance, and repeat generic advice even when a student struggles or submits feedback. PrepMate AI solves this by remembering goals and weaknesses across sessions, scoring quizzes objectively on the backend, and adapting future difficulty and roadmaps over time.

---

## Main Features

- **Contextual AI Placement Agent (`/assistant`):** Understands career goals, asks one focused clarification question when essential details are missing, and generates phased study roadmaps.
- **Persistent Long-Term Memory (`/memory`):** Extracts, validates, deduplicates, and retrieves career goals, skills, strengths, weaknesses, and learning preferences across separate conversations.
- **Adaptive Practice Quizzes (`/quiz`):** Generates topic-tailored MCQs, output-prediction, debugging, concept, and aptitude questions with answers hidden until backend evaluation.
- **Deterministic Progress & Feedback (`/progress`, `/dashboard`):** Calculates topic accuracy, strong/weak/improving/declining classifications, and integrates student feedback into difficulty adjustments with `Observed / Learned / Changed / Why` explanations.
- **Adaptive Learning Plans (`/learning-plans`):** Tracks roadmap phases and daily tasks, and updates plans from quiz history, feedback, and memory while preserving completed tasks.
- **Profile, Themes & Demo Controls (`/profile`, `/settings`):** Student preferences, Light/Dark Brilliant Azure themes persisted in `localStorage`, and repeatable Hackathon Demo seed/reset controls.

---

## Architecture Overview

```text
React + Vite Frontend (HttpOnly JWT cookie + CSRF-protected REST JSON)
        │
        ▼
FastAPI Backend (/api/auth, /api/health, /api/chat, /api/planning, /api/memory, /api/learning)
        │
        ├──► PlacementAgent (GoalAnalyzer, ClarificationEngine, PlanningEngine, TaskGenerator)
        ├──► AIProvider (Official Groq SDK, Validated JSON, Timeout & Error Mapping)
        ├──► Memory System (MemoryExtractor, MemoryRetriever, MemoryValidationService, MemoryService)
        ├──► Adaptive Learning (QuizGenerator, QuizEvaluationService, PerformanceAnalyzer, AdaptiveLearningEngine)
        └──► SQLite + SQLAlchemy (registered users, existing user-scoped data, safe additive schema)
```

Detailed diagrams and documentation are in [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md), [docs/TECHNICAL_WRITEUP.md](./docs/TECHNICAL_WRITEUP.md), and [docs/FINAL_PROJECT_REPORT.md](./docs/FINAL_PROJECT_REPORT.md).

---

## Technology Stack

- **Frontend:** React 19, Vite 6, JavaScript, HTML5, CSS3 (separate modular CSS files, no Tailwind CSS), React Router DOM, React Icons.
- **Backend:** Python 3.11+ (3.12+ compatible), FastAPI, Pydantic / Pydantic Settings, SQLAlchemy, Uvicorn.
- **Database:** SQLite (`prepmate.db`).
- **Authentication:** Argon2 password hashes and signed JWT access cookies with CSRF protection.
- **AI SDK:** Official Groq Python SDK (`groq`), centralized behind a backend-only provider abstraction.
- **Testing:** `pytest`, `httpx` (`FastAPI TestClient`), isolated temporary SQLite databases, mocked AI-provider test doubles.

---

## Screenshots (Placeholders)

> Screenshots have not been captured in this headless environment. Replace these placeholders with live captures before final showcase:
> - `[Placeholder: Dashboard – Adaptive Learning Level, Strong/Weak Topics & Weekly Chart]`
> - `[Placeholder: AI Assistant – Clarification Chips & Personalized Roadmap Card]`
> - `[Placeholder: Practice Quiz – Active Question & Backend-Evaluated Explanation Review]`
> - `[Placeholder: My Memory – Categorized Long-Term Memories & Profile Summary]`

---

## Folder Structure

```text
vlinder/
├── backend/
│   ├── app/
│   │   ├── agents/          # PlacementAgent, GoalAnalyzer, Clarification, Planning, Task, Memory & Adaptive Engines
│   │   ├── api/routes/      # health.py, chat.py, planning.py, memory.py, learning.py
│   │   ├── core/            # config.py, prompts.py
│   │   ├── database/        # session.py (SQLite engine, PRAGMA foreign_keys, safe migrations)
│   │   ├── models/          # conversation.py, memory.py, learning.py
│   │   ├── schemas/         # common.py, health.py, chat.py, planning.py, memory.py, learning.py
│   │   ├── services/        # ai_provider.py, conversation_service.py, memory_service.py,
│   │   │                    # memory_validation_service.py, quiz_evaluation_service.py,
│   │   │                    # adaptive_recommendation_service.py, ai_response_service.py, demo_seed_service.py
│   │   ├── utils/           # user_identity.py (UUID validation)
│   │   └── main.py
│   ├── tests/               # test_health.py, test_ai_agent.py, test_memory_system.py,
│   │                        # test_adaptive_learning.py, test_security_and_hardening.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/      # AdaptiveInsights, Chart, ChatInput, ChatMessage, Common, Feedback, Navbar, ProgressCard, Sidebar, StatCard, TaskCard
│   │   ├── context/         # ThemeContext.jsx, AppContext.jsx
│   │   ├── data/            # mockData.js
│   │   ├── layouts/         # MainLayout.jsx
│   │   ├── pages/           # LandingPage, Dashboard, Assistant, Quiz, LearningPlans, Progress, Profile, Memory, Settings
│   │   ├── services/        # httpClient.js, api.js, chatService.js, memoryService.js, learningService.js, userIdentityService.js
│   │   ├── styles/          # variables.css, themes.css, global.css
│   │   └── utils/           # navigation.js
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── docs/                    # DEMO_SCRIPT.md, ARCHITECTURE.md, TECHNICAL_WRITEUP.md, JUDGE_QA.md,
│                            # LIVE_DEMO_CHECKLIST.md, GITHUB_SUBMISSION_CHECKLIST.md, FINAL_PROJECT_REPORT.md
├── .gitignore
└── README.md
```

---

## Prerequisites

- Node.js `v20+` and `npm`
- Python `3.11+` (Python `3.12+` supported)
- A Groq API key (`GROQ_API_KEY`) for live AI chat, quiz generation, and roadmap generation

---

## Backend Setup

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

---

## Frontend Setup

```bash
cd frontend
npm install
```

---

## Environment Configuration

1. If `backend/.env` does not exist, copy `backend/.env.example` to `backend/.env`. If it already exists, preserve its contents and merge the new AI settings, then add your Groq API key:

```env
APP_NAME=PrepMate AI Backend
APP_ENV=development
DEBUG=True
API_PREFIX=/api
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
DATABASE_URL=sqlite:///./prepmate.db
AI_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-20b
JWT_SECRET_KEY=generate-a-random-secret-of-at-least-32-characters
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REMEMBER_ME_EXPIRE_DAYS=14
AUTH_COOKIE_SECURE=False
AUTH_COOKIE_SAMESITE=lax
AI_TEMPERATURE=0.3
AI_MAX_OUTPUT_TOKENS=4096
AI_TIMEOUT_MS=30000
```

For production, set `JWT_SECRET_KEY` to a cryptographically random value of at least 32 characters, set `AUTH_COOKIE_SECURE=True`, and configure `CORS_ORIGINS` with only the trusted frontend origins. The development server generates an ephemeral process-local signing secret if none is set; sessions are invalidated when that process restarts. Never expose the signing secret through a `VITE_` variable.

`openai/gpt-oss-20b` is listed by Groq as supporting structured outputs. Model availability, account eligibility, and rate limits can change; confirm current access in your Groq console. Automated tests mock provider calls and do not verify live credentials or connectivity.
This configuration does not guarantee zero-cost usage: confirm any free allowance and current per-token pricing in your Groq account before relying on it for a free-tier deployment.

2. Optional frontend override: copy `frontend/.env.example` to `frontend/.env`:

```env
VITE_API_BASE_URL=http://localhost:8000
```

---

## Run Instructions

**Start Backend (from `backend/`):**

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Start Frontend (from `frontend/`):**

```bash
npm run dev
```

Open `http://localhost:5173` in your browser.

On first use, select **Create account** and register with a password of at least 12 characters containing uppercase and lowercase letters, a number, and a symbol. Sign in afterward; the account's learning APIs and browser-persisted dashboard state are scoped to that user.

---

## Testing Instructions

**Backend Automated Tests (from `backend/`, uses temporary SQLite DBs and mocked provider calls):**

```bash
pytest -v
```

**Frontend Production Build Verification (from `frontend/`):**

```bash
npm run build
```

**Authentication workflow:** register a user, repeat registration to verify duplicate email/username conflicts, sign in with valid and invalid credentials, refresh while signed in, then log out. Verify `/api/learning/performance` and `/api/memory` return `401` without a session cookie; verify a signed-in request works, state-changing requests require the CSRF token, and a second account cannot see the first account's backend learning or memory records.

---

## API Documentation

- **Health:** `GET /api/health`
- **Chat & Planning:**
  - `POST /api/chat/message`
  - `GET /api/chat/conversations/{conversation_id}`
  - `POST /api/planning/generate`
- **Long-Term Memory (`X-User-Id` UUID header required):**
  - `GET /api/memory` (`?category=`)
  - `GET /api/memory/summary`, `GET /api/memory/profile`, `GET /api/memory/categories`
  - `PUT /api/memory/{memory_id}`, `DELETE /api/memory/{memory_id}`, `DELETE /api/memory?confirm=true`
- **Adaptive Learning (`X-User-Id` UUID header required):**
  - `POST /api/learning/quiz/generate`, `POST /api/learning/quiz/{quiz_id}/submit`, `GET /api/learning/quiz/history`
  - `GET /api/learning/performance`, `GET /api/learning/performance/{topic}`, `GET /api/learning/recommendations`
  - `POST /api/learning/feedback`, `GET /api/learning/activities`, `POST /api/learning/activities/{activity_id}/complete`
  - `POST /api/learning/plan/adapt`
  - `POST /api/learning/demo/seed`, `POST /api/learning/demo/reset`

Interactive Swagger docs are served at `http://127.0.0.1:8000/docs` when `APP_ENV` is not `production`.

---

## Security Considerations

- **Credential Protection:** `GROQ_API_KEY` stays strictly in `backend/.env` (excluded by `.gitignore`) and is never logged or exposed to the React client.
- **User Isolation:** All database queries for conversations, memories, quizzes, performance, feedback, and activities are scoped to a validated UUID `X-User-Id`.
- **Prompt Injection Defense:** User inputs and stored memories are wrapped in `<untrusted_user_message>` and `<stored_student_memory>` delimiters, and `MemoryValidationService` rejects API keys, private keys, `<script>` tags, and instruction-override phrases.
- **Backend Quiz Integrity:** Correct answers and explanations are omitted prior to submission, duplicate quiz submissions return `409 Conflict`, and scores are calculated exclusively on the backend.
- **Production Safety:** `APP_ENV=production` automatically forces `DEBUG=False` and disables OpenAPI docs endpoints.

---

## Demo Instructions

See [docs/DEMO_SCRIPT.md](./docs/DEMO_SCRIPT.md) and [docs/LIVE_DEMO_CHECKLIST.md](./docs/LIVE_DEMO_CHECKLIST.md) for the 3-minute walkthrough:

1. Start both servers and open **Settings** (`/settings`).
2. Click **Load Hackathon Demo (Sessions 1–4)** to seed the repeatable Java Developer history (`Java Basics 90%`, `String Manipulation 25% -> 35%`, repeated `"Questions are too difficult"` feedback, and `75%` improvement in Session 4) using real backend evaluation and memory logic.
3. Inspect `/progress`, `/memory`, and `/dashboard` to see deterministic mastery trends and adaptive insights.
4. Open `/assistant` in a new conversation and ask `"Give me a new placement preparation plan"` (or click **Adapt Plan from My Progress** on `/learning-plans`) to demonstrate Session 5 cross-session adaptation.
5. Click **Reset Backend Demo Only** in `/settings` to remove only demo-tagged data without deleting unrelated personal data.

---

## Known Limitations

- **Anonymous User Identification:** Uses a browser-persisted UUID (`localStorage`) rather than full login/OAuth authentication.
- **External Groq API Key Required:** Live LLM responses, quiz generation, and roadmap adaptation require a valid `GROQ_API_KEY`, model access, and outbound network connectivity; automated tests use mocked provider outputs. Live API connectivity has not been verified as part of this migration.
- **Browser Visual Verification:** Automated frontend verification covered Vite production builds and HTTP `200` route checks; interactive multi-viewport browser checks are documented for manual verification.
