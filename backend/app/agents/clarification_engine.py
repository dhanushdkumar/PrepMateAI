"""Clarification Engine: asks one focused follow-up question when key context is missing."""

import json

from app.core.prompts import CLARIFICATION_INSTRUCTION
from app.schemas.chat import ClarificationModelOutput
from app.schemas.common import CollectedInformation
from app.services.ai_provider import AIProvider


class ClarificationEngine:
    """Generates targeted single-question clarifications for missing student inputs."""

    def __init__(self, ai_provider: AIProvider) -> None:
        self.ai_provider = ai_provider

    def generate_question(
        self,
        *,
        latest_message: str,
        history: list[dict[str, str]],
        collected_info: CollectedInformation,
        missing_fields: list[str],
        memory_context: str = "",
    ) -> ClarificationModelOutput:
        """Ask the single most helpful clarification question with optional quick actions."""
        history_block = "\n".join(
            f"{item['role'].upper()}: {item['content']}" for item in history[-8:]
        ) or "No prior messages."

        memory_section = (
            f"<stored_student_memory>\n{memory_context}\n</stored_student_memory>\n\n"
            if memory_context
            else ""
        )

        prompt = (
            f"{memory_section}"
            f"Collected Information So Far:\n"
            f"{json.dumps(collected_info.model_dump(), indent=2)}\n\n"
            f"Missing Essential Fields (in priority order): {missing_fields}\n\n"
            f"<untrusted_history>\n{history_block}\n</untrusted_history>\n\n"
            f"<untrusted_user_message>\n{latest_message}\n</untrusted_user_message>\n\n"
            "Ask ONE clear clarification question to gather the next missing essential detail. "
            "Do not re-ask details already known in Long-Term Student Memory or Collected Information. "
            "Do not generate a full roadmap yet. Include concise `suggested_actions` options."
        )

        result = self.ai_provider.generate_structured(
            prompt=prompt,
            response_schema=ClarificationModelOutput,
            system_instruction=CLARIFICATION_INSTRUCTION,
            temperature=0.35,
        )
        result.requires_clarification = True
        if not result.intent:
            result.intent = "goal_clarification"
        return result
