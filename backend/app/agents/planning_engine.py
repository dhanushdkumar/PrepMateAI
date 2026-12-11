"""Planning Engine: generates personalized placement preparation roadmaps."""

import json

from app.agents.task_generator import TaskGenerator
from app.core.prompts import PLANNING_INSTRUCTION
from app.schemas.common import CollectedInformation
from app.schemas.planning import RoadmapGenerationModelOutput
from app.services.ai_provider import AIProvider


class PlanningEngine:
    """Generates structured preparation roadmaps tailored to student goals and constraints."""

    def __init__(
        self,
        ai_provider: AIProvider,
        task_generator: TaskGenerator | None = None,
    ) -> None:
        self.ai_provider = ai_provider
        self.task_generator = task_generator or TaskGenerator()

    def generate_roadmap(
        self,
        *,
        collected_info: CollectedInformation,
        goal_context: str = "",
        history: list[dict[str, str]] | None = None,
        memory_context: str = "",
        system_instruction_override: str | None = None,
    ) -> RoadmapGenerationModelOutput:
        """Create a validated, task-normalized placement preparation roadmap."""
        history_block = "\n".join(
            f"{item['role'].upper()}: {item['content']}" for item in (history or [])[-8:]
        )

        memory_section = (
            f"<stored_student_memory>\n{memory_context}\n</stored_student_memory>\n\n"
            if memory_context
            else ""
        )

        prompt = (
            f"{memory_section}"
            f"Student Profile & Goals:\n"
            f"{json.dumps(collected_info.model_dump(), indent=2)}\n\n"
            f"<untrusted_user_message>\n{goal_context or collected_info.career_objective or 'Placement preparation'}\n</untrusted_user_message>\n\n"
            + (f"<untrusted_history>\n{history_block}\n</untrusted_history>\n\n" if history_block else "")
            + "Generate a practical, phased placement roadmap incorporating the student's known "
            "weaknesses, strengths, and learning preferences, with concrete daily_tasks per phase, "
            "subjects, topics, learning objectives, durations, priorities, and difficulties."
        )

        raw_output = self.ai_provider.generate_structured(
            prompt=prompt,
            response_schema=RoadmapGenerationModelOutput,
            system_instruction=system_instruction_override or PLANNING_INSTRUCTION,
            temperature=0.3,
        )

        normalized_roadmap = self.task_generator.normalize_roadmap_tasks(raw_output.roadmap)
        return RoadmapGenerationModelOutput(
            message=raw_output.message,
            roadmap=normalized_roadmap,
            suggested_actions=raw_output.suggested_actions,
        )
