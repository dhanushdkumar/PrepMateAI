"""Memory Retrieval Engine: retrieves user-scoped memories relevant to the current turn."""

import re
from dataclasses import dataclass

from app.models.memory import UserMemory
from app.schemas.common import CollectedInformation
from app.services.memory_service import MemoryService

CATEGORY_PRIORITY_WEIGHTS: dict[str, float] = {
    "career_goal": 5.0,
    "weaknesses": 3.5,
    "preferences": 3.0,
    "skills": 2.5,
    "study_habits": 2.0,
    "feedback": 2.0,
    "strengths": 1.5,
    "learning_history": 1.0,
}

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "give",
    "help", "how", "i", "in", "is", "it", "me", "my", "of", "on", "or",
    "please", "prepare", "prep", "provide", "show", "the", "to", "want", "with",
}


def _tokenize(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return {tok for tok in tokens if len(tok) > 2 and tok not in STOPWORDS}


@dataclass
class RetrievedMemoryContext:
    """Concise, user-scoped long-term memory context passed to PlacementAgent."""

    seed_info: CollectedInformation
    memories: list[UserMemory]
    context_text: str


class MemoryRetriever:
    """Retrieves and ranks relevant stored memories strictly scoped to user_id."""

    def retrieve(
        self,
        *,
        user_id: str,
        query: str,
        memory_service: MemoryService,
        max_memories: int = 12,
    ) -> RetrievedMemoryContext:
        """Retrieve relevant profile context and prioritized memories for the user."""
        profile = memory_service.get_user_profile(user_id)
        all_memories = memory_service.get_user_memories(user_id, limit=100)

        seed_info = CollectedInformation(
            career_objective=profile.career_goal,
            target_role=profile.target_role,
            programming_language=profile.programming_language,
            skill_level=profile.skill_level,
            daily_study_hours=profile.daily_study_hours,
            target_date=profile.target_date,
        )

        query_tokens = _tokenize(query)

        scored_memories: list[tuple[float, UserMemory]] = []
        for mem in all_memories:
            base_score = CATEGORY_PRIORITY_WEIGHTS.get(mem.category, 1.0)
            mem_tokens = _tokenize(f"{mem.category} {mem.memory_key.replace('_', ' ')} {mem.memory_value}")
            overlap_count = len(query_tokens & mem_tokens)
            relevance_score = base_score + (overlap_count * 4.0) + (mem.confidence * 2.0)

            # Avoid sending low-priority unrelated history if no keyword overlap and list is large
            scored_memories.append((relevance_score, mem))

        scored_memories.sort(key=lambda pair: pair[0], reverse=True)
        selected = [mem for _, mem in scored_memories[:max_memories]]

        lines: list[str] = []
        if profile.target_role:
            lines.append(f"- Target Role: {profile.target_role}")
        if profile.career_goal and profile.career_goal != profile.target_role:
            lines.append(f"- Career Goal: {profile.career_goal}")
        if profile.programming_language:
            lines.append(f"- Preferred Programming Language: {profile.programming_language}")
        if profile.skill_level:
            lines.append(f"- Current Skill Level: {profile.skill_level}")
        if profile.daily_study_hours is not None:
            lines.append(f"- Daily Study Hours: {profile.daily_study_hours}")
        if profile.target_date:
            lines.append(f"- Target Date: {profile.target_date}")

        for mem in selected:
            label = mem.category.replace("_", " ").title()
            lines.append(f"- [{label}] {mem.memory_value}")

        context_text = (
            "Long-Term Student Memory (from previous sessions, scoped to this student):\n"
            + "\n".join(lines)
            if lines
            else "No long-term memories stored for this student yet."
        )

        return RetrievedMemoryContext(
            seed_info=seed_info,
            memories=selected,
            context_text=context_text,
        )
