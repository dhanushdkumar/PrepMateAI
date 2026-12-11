"""Goal Analyzer: extracts and merges student placement preparation context."""

import json

from app.core.prompts import GOAL_ANALYZER_INSTRUCTION
from app.schemas.chat import GoalAnalysisModelOutput
from app.schemas.common import CollectedInformation
from app.services.ai_provider import AIProvider

ESSENTIAL_FIELDS = ("target_role", "programming_language", "skill_level", "daily_study_hours")


def merge_collected_information(
    existing: CollectedInformation,
    extracted: CollectedInformation,
) -> CollectedInformation:
    """Merge newly extracted fields onto previously collected student context."""
    existing_data = existing.model_dump()
    extracted_data = extracted.model_dump()
    merged = {
        key: extracted_data[key] if extracted_data.get(key) not in (None, "") else existing_data.get(key)
        for key in existing_data
    }
    return CollectedInformation(**merged)


def compute_missing_fields(info: CollectedInformation) -> list[str]:
    """Deterministically verify which essential placement fields are still missing."""
    data = info.model_dump()
    missing: list[str] = []
    for field in ESSENTIAL_FIELDS:
        val = data.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
    return missing


class GoalAnalyzer:
    """Analyzes student messages and conversation context to extract placement goals."""

    def __init__(self, ai_provider: AIProvider) -> None:
        self.ai_provider = ai_provider

    def analyze(
        self,
        *,
        latest_message: str,
        history: list[dict[str, str]],
        existing_info: CollectedInformation,
        memory_context: str = "",
    ) -> GoalAnalysisModelOutput:
        """Analyze goal intent and merge extracted student parameters."""
        history_block = "\n".join(
            f"{item['role'].upper()}: {item['content']}" for item in history[-10:]
        ) or "No prior messages."

        memory_section = (
            f"<stored_student_memory>\n{memory_context}\n</stored_student_memory>\n\n"
            if memory_context
            else ""
        )

        prompt = (
            f"{memory_section}"
            f"Previously Collected Information:\n"
            f"{json.dumps(existing_info.model_dump(), indent=2)}\n\n"
            f"<untrusted_history>\n{history_block}\n</untrusted_history>\n\n"
            f"<untrusted_user_message>\n{latest_message}\n</untrusted_user_message>\n\n"
            "Extract updated collected_information, determine intent, and evaluate if "
            "essential information is sufficient to create a tailored roadmap."
        )

        result = self.ai_provider.generate_structured(
            prompt=prompt,
            response_schema=GoalAnalysisModelOutput,
            system_instruction=GOAL_ANALYZER_INSTRUCTION,
            temperature=0.1,
        )

        merged_info = merge_collected_information(existing_info, result.collected_information)
        missing = compute_missing_fields(merged_info)

        return GoalAnalysisModelOutput(
            intent=result.intent or "placement_preparation",
            is_placement_goal=result.is_placement_goal,
            has_sufficient_information=len(missing) == 0 and result.has_sufficient_information,
            missing_fields=missing,
            collected_information=merged_info,
        )
