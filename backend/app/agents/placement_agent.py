"""Placement Agent: orchestrates goal analysis, memory context, clarification, and planning."""

import json
from dataclasses import dataclass

from app.agents.clarification_engine import ClarificationEngine
from app.agents.goal_analyzer import GoalAnalyzer
from app.agents.planning_engine import PlanningEngine
from app.core.prompts import ADAPTIVE_ROADMAP_INSTRUCTION, FOLLOW_UP_INSTRUCTION
from app.schemas.chat import FollowUpModelOutput
from app.schemas.common import CollectedInformation
from app.schemas.planning import PreparationRoadmap
from app.services.ai_provider import AIProvider


@dataclass
class AgentTurnResult:
    """Structured outcome returned by PlacementAgent.process_turn."""

    message: str
    intent: str
    requires_clarification: bool
    collected_information: CollectedInformation
    roadmap: PreparationRoadmap | None
    suggested_actions: list[str]


class PlacementAgent:
    """Stateful multi-step agent coordinating placement preparation workflows."""

    def __init__(self, ai_provider: AIProvider) -> None:
        self.ai_provider = ai_provider
        self.goal_analyzer = GoalAnalyzer(ai_provider)
        self.clarification_engine = ClarificationEngine(ai_provider)
        self.planning_engine = PlanningEngine(ai_provider)

    def _answer_follow_up(
        self,
        *,
        latest_message: str,
        history: list[dict[str, str]],
        collected_info: CollectedInformation,
        existing_roadmap: PreparationRoadmap | None,
        memory_context: str = "",
    ) -> FollowUpModelOutput:
        """Handle contextual follow-up or personalized practice queries."""
        history_block = "\n".join(
            f"{item['role'].upper()}: {item['content']}" for item in history[-10:]
        ) or "New conversation session."
        roadmap_summary = existing_roadmap.roadmap_title if existing_roadmap else "None in this session"
        memory_section = f"{memory_context}\n\n" if memory_context else ""

        prompt = (
            f"{memory_section}"
            f"Student Context:\n{json.dumps(collected_info.model_dump(), indent=2)}\n\n"
            f"Existing Roadmap: {roadmap_summary}\n\n"
            f"Conversation History:\n{history_block}\n\n"
            f"Latest Student Question:\n{latest_message}\n\n"
            "Provide tailored, actionable placement guidance or practice exercises that explicitly "
            "reference relevant remembered goals, weaknesses, and learning preferences."
        )

        return self.ai_provider.generate_structured(
            prompt=prompt,
            response_schema=FollowUpModelOutput,
            system_instruction=FOLLOW_UP_INSTRUCTION,
            temperature=0.35,
        )

    def process_turn(
        self,
        *,
        user_message: str,
        history: list[dict[str, str]],
        existing_info: CollectedInformation,
        existing_roadmap: PreparationRoadmap | None = None,
        memory_context: str = "",
        has_long_term_memory: bool = False,
    ) -> AgentTurnResult:
        """Execute the agent workflow for a single conversation turn."""
        # Step 1: Goal Analysis & Information Check (seeded with memory context)
        analysis = self.goal_analyzer.analyze(
            latest_message=user_message,
            history=history,
            existing_info=existing_info,
            memory_context=memory_context,
        )

        # Step 2: Determine whether the user wants a roadmap or personalized follow-up/practice
        wants_new_roadmap = analysis.intent == "roadmap_generation" or any(
            kw in user_message.lower()
            for kw in ("roadmap", "study plan", "schedule", "regenerate", "create plan")
        )

        if (
            (existing_roadmap is not None or has_long_term_memory)
            and not wants_new_roadmap
            and analysis.has_sufficient_information
            and analysis.intent == "follow_up_guidance"
        ):
            follow_up = self._answer_follow_up(
                latest_message=user_message,
                history=history,
                collected_info=analysis.collected_information,
                existing_roadmap=existing_roadmap,
                memory_context=memory_context,
            )
            return AgentTurnResult(
                message=follow_up.message,
                intent=follow_up.intent,
                requires_clarification=follow_up.requires_clarification,
                collected_information=analysis.collected_information,
                roadmap=None,
                suggested_actions=follow_up.suggested_actions,
            )

        # Step 3: Missing Information -> Clarification Engine
        if not analysis.has_sufficient_information or analysis.missing_fields:
            clarification = self.clarification_engine.generate_question(
                latest_message=user_message,
                history=history,
                collected_info=analysis.collected_information,
                missing_fields=analysis.missing_fields,
                memory_context=memory_context,
            )
            return AgentTurnResult(
                message=clarification.message,
                intent=clarification.intent,
                requires_clarification=True,
                collected_information=analysis.collected_information,
                roadmap=None,
                suggested_actions=clarification.suggested_actions,
            )

        # Step 4: Sufficient Information -> Planning Engine + Task Generator
        use_adaptive_prompt = "Adaptive Learning Performance" in memory_context
        plan_output = self.planning_engine.generate_roadmap(
            collected_info=analysis.collected_information,
            goal_context=user_message,
            history=history,
            memory_context=memory_context,
            system_instruction_override=(
                ADAPTIVE_ROADMAP_INSTRUCTION if use_adaptive_prompt else None
            ),
        )
        return AgentTurnResult(
            message=plan_output.message,
            intent="roadmap_generation",
            requires_clarification=False,
            collected_information=analysis.collected_information,
            roadmap=plan_output.roadmap,
            suggested_actions=plan_output.suggested_actions,
        )
