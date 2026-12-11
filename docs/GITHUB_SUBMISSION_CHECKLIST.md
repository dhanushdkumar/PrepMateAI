# GitHub Repository Submission Checklist

- **Suggested Repository Name:** `prepmate-ai`
- **Suggested Description:** *PrepMate AI – Adaptive AI Placement Preparation Sidekick built with React, Vite, FastAPI, SQLite, and the official Groq Python SDK.*

---

## 1. Pre-Push Verification Checklist

- [ ] **README Verification:** Confirm [README.md](../README.md) matches actual setup commands, port numbers (`8000` backend, `5173` frontend), endpoints, and known limitations.
- [ ] **Source Folder Verification:**
  - `frontend/src/` contains clean modular pages, components, services, contexts, and separate CSS files (no Tailwind CSS, no inline `style={}`).
  - `backend/app/` contains `agents/`, `api/routes/`, `core/`, `database/`, `models/`, `schemas/`, `services/`, `utils/`, and `main.py`.
  - `docs/` contains all presentation, architecture, technical, QA, and demo checklists.
- [ ] **Environment & Secret Hygiene:**
  - Confirm `backend/.env` is **NOT** tracked by Git (`git status` should never list `.env` or `*.db`).
  - Confirm [backend/.env.example](../backend/.env.example) contains `AI_PROVIDER=groq`, `GROQ_API_KEY=` (blank placeholder), and a configurable `GROQ_MODEL`.
  - Confirm [frontend/.env.example](../frontend/.env.example) contains only `VITE_API_BASE_URL=http://localhost:8000` (no API keys).
- [ ] **`.gitignore` Verification:** Excludes `.env`, `.env.*` (except `!.env.example`), `.venv/`, `venv/`, `node_modules/`, `__pycache__/`, `.pytest_cache/`, `*.db`, `*.sqlite*`, `frontend/dist/`, `*.log`, `.vscode/`, `.idea/`.
- [ ] **Automated Tests & Build Verification:**
  - Run `pytest -v` inside `backend/` → confirm all tests pass.
  - Run `npm run build` inside `frontend/` → confirm clean production bundle with 0 errors.

---

## 2. Recommended Clean Commit Sequence (When Ready to Commit)

Do not fabricate commit history; if committing clean milestone slices from a fresh repository:

1. `chore: initialize project architecture, FastAPI health check, and React Vite scaffold`
2. `feat(frontend): implement PrepMate AI SaaS UI, dark/light theme, and dashboard views`
3. `feat(ai): integrate official Groq SDK and stateful PlacementAgent workflow`
4. `feat(memory): add user-scoped long-term memory extraction, retrieval, and My Memory UI`
5. `feat(adaptive): implement quiz generation, backend evaluation, feedback, and adaptive roadmaps`
6. `security(hardening): enforce SQLite foreign keys, prompt delimiters, timeouts, and comprehensive tests`
7. `docs: add hackathon demo script, architecture diagram, technical write-up, and judge Q&A`

---

## 3. Final Push Checklist

- [ ] Verify `git status` shows zero `.env` or `.db` runtime files staged.
- [ ] Verify `git diff` contains no hardcoded API keys or local machine secrets.
- [ ] Confirm GitHub repository visibility and license match hackathon rules before pushing.
