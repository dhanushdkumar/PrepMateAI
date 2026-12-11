# PrepMate AI – Three-Minute Hackathon Demo Script

> **Goal:** Show judges in 3 minutes why PrepMate AI is an **adaptive AI placement sidekick**, not a generic one-shot Q&A chatbot.

---

### 0:00 – 0:20 | Introduction (The Problem)

"Students preparing for technical placements often waste weeks following generic study plans or asking generic AI chatbots for advice that resets every time they open a new tab. Generic chatbots don't remember your weaknesses, don't check how you scored on yesterday's quiz, and don't adapt when topics feel too hard.

**PrepMate AI** fixes that—it's an adaptive placement preparation sidekick that clarifies your goal, remembers your context across sessions, scores your quizzes on the backend, and evolves your study plan as you improve."

---

### 0:20 – 0:50 | AI Assistant (Goal Analysis & Clarification)

*(Open `/assistant`)*

"Watch what happens when I tell PrepMate AI: *'I want to prepare for placements.'* Instead of dumping a random 10-page roadmap, the **PlacementAgent** checks what is missing and asks **one focused clarification question**—like my target role, skill level, and daily study hours—with one-click reply chips.

Once I answer—*Java Developer, intermediate, 3 hours a day*—it generates a structured, phased roadmap with concrete daily tasks that I can save straight into **Learning Plans**."

---

### 0:50 – 1:20 | Long-Term Memory (Cross-Session Recall)

*(Open `/memory`)*

"Everything meaningful from my conversations is extracted into user-scoped **Long-Term Memory**—career goals, skills, strengths, weaknesses, and learning preferences—and stored in SQLite.

I can inspect every memory by category, edit any entry if my goals change, or clear them without deleting my conversation history. Because memories are scoped to my persistent user ID, PrepMate AI still knows me even when I start a brand-new conversation."

---

### 1:20 – 1:55 | Adaptive Learning (Backend Quiz Scoring & Diagnostics)

*(Open `/quiz` or `/progress` — optionally pre-loaded with the repeatable Hackathon Demo via Settings)*

"Next, let's look at real performance tracking. In **Practice Quiz**, PrepMate AI generates topic-specific questions and withholds the answers until I submit. All scoring happens deterministically on the FastAPI backend—never in the browser.

In our demo student's history:
- **Java Basics** scored **90%** → classified as a **Strong** topic.
- **String Manipulation** scored **25%** in Session 1 and **35%** in Session 2 → flagged as a **Weak** topic needing foundational work."

---

### 1:55 – 2:25 | Feedback-Driven Adaptation

*(Show `FeedbackForm` and `AdaptiveInsightsCard` on `/progress` or `/dashboard`)*

"Numbers alone aren't enough—student confidence matters. In Session 3, when the student submits feedback saying *'Questions are too difficult'* and asks for practical examples, the **Adaptive Learning Engine** combines that repeated feedback with the low accuracy, steps recommended difficulty down from **intermediate** to **beginner**, and explains *what it observed, what it learned, and why it changed*.

In Session 4, after practicing beginner string drills, the student scores **75%**—and the **Performance Analyzer** automatically flags String Manipulation as **Improving**."

---

### 2:25 – 2:50 | Session 5 Demonstration (A Different, Better Plan)

*(Open `/assistant` in a brand-new conversation, or click **Adapt Plan from My Progress** on `/learning-plans`)*

"Now for the real test—**Session 5**. I start a **brand-new conversation** and ask: *'Give me a new placement preparation plan.'*

Instead of repeating Session 1's generic plan, PrepMate AI pulls my long-term memories, my 90% Java Basics score, my String Manipulation improvement trend, and my feedback for practical drills. The updated roadmap condenses Java Basics into quick revision and prioritizes practical String Manipulation mastery—while preserving my completed tasks."

---

### 2:50 – 3:00 | Conclusion

"A normal chatbot answers one prompt at a time. **PrepMate AI** remembers your journey, measures your real quiz performance, listens to your feedback, and adapts with you all the way to placement day. Thank you!"
