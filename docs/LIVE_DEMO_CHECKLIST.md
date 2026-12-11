# PrepMate AI – Live Demonstration Checklist

## A. Before the Demo

- [ ] **Backend Starts Cleanly:** From `backend/`, run `.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000`.
- [ ] **Frontend Starts Cleanly:** From `frontend/`, run `npm run dev` and open `http://localhost:5173`.
- [ ] **Database Accessible:** Confirm `GET http://127.0.0.1:8000/api/health` returns `200 {"status":"success","message":"PrepMate AI Backend is running"}`.
- [ ] **Groq API Key Configured:** Confirm a valid `GROQ_API_KEY` is set in `backend/.env` and the selected `GROQ_MODEL` is accessible to the account; verify live connectivity before presenting AI output as live.
- [ ] **Demo Data Prepared:** Open **Settings** (`/settings`) and click **Load Hackathon Demo (Sessions 1–4)** (or reset first via **Reset Backend Demo Only** for a fresh start).
- [ ] **Browser Ready:** Verify dark/light theme readability, clear unrelated browser tabs, and zoom level at `100%`.

---

## B. During the Demo

1. **AI Assistant (`/assistant`):**
   - Start with `"I want to prepare for placements."` to demonstrate single-question clarification.
   - Reply with role, level, and daily hours to show structured roadmap generation + `"Save Tasks to Plan"`.
2. **My Memory (`/memory`):**
   - Show categorized long-term memories (Career Goals, Skills, Weaknesses, Preferences), edit a memory value, and highlight the profile summary.
3. **Practice Quiz (`/quiz`):**
   - Generate or review a quiz, submit answers, and point out backend-verified scoring and explanations.
4. **Progress & Adaptive Insights (`/progress`):**
   - Show Java Basics (`90%` Strong), String Manipulation (`25%` → `35%` → `75%` Improving), and the `Observed / Learned / Changed / Why` explanation panel.
5. **Feedback Submission:**
   - Submit feedback (e.g., `"Questions are too difficult"`) and show immediate strategy/difficulty feedback.
6. **Session 5 Adaptation (`/assistant` or `/learning-plans`):**
   - Click **New Conversation** in `/assistant` and ask `"Give me a new placement preparation plan"` (or click **Adapt Plan from My Progress** on `/learning-plans`) to demonstrate cross-session adaptation.

---

## C. Backup Plan (If External Groq Network / Quota Is Unavailable)

> **Integrity Rule:** Never present a mocked or pre-seeded output as a live Groq response.

If live Groq API access is unavailable during presentation:
1. Clearly explain to judges that automated tests mock external provider calls and walk through the **real deterministic backend systems** running live on SQLite:
   - Load the repeatable **Hackathon Demo (Sessions 1–4)** in **Settings**.
   - Demonstrate **My Memory** CRUD (`GET / PUT / DELETE` against live SQLite).
   - Demonstrate **My Progress** and **Dashboard** computing real deterministic metrics (`Java Basics 90%`, `String Manipulation 25% -> 35% -> 75%`), `AdaptiveInsightsCard` (`Observed / Learned / Changed / Why`), and **Live Feedback Submission** (`POST /api/learning/feedback`) adjusting difficulty immediately without needing an LLM call.
   - Show the automated 14-step end-to-end test output (`pytest -v`) proving full `PlacementAgent` + `PlanningEngine` cross-session adaptation.
