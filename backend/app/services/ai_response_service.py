"""Application service coordinating PlacementAgent, long-term memory, and DB persistence."""

import logging
from uuid import uuid4

from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from app.agents.adaptive_learning_engine import AdaptiveLearningEngine
from app.agents.goal_analyzer import merge_collected_information
from app.agents.memory_extractor import MemoryExtractor
from app.agents.memory_retriever import MemoryRetriever
from app.agents.placement_agent import PlacementAgent
from app.agents.planning_engine import PlanningEngine
from app.core.prompts import ADAPTIVE_ROADMAP_INSTRUCTION
from app.models.learning import LearningPlanSnapshot
from app.schemas.chat import (
    ChatMessageRequest,
    ChatMessageResponse,
    ConversationHistoryResponse,
)
from app.schemas.common import CollectedInformation
from app.schemas.planning import PlanningGenerateRequest, PlanningGenerateResponse
from app.services.conversation_service import ConversationService
from app.services.ai_provider import AIProvider
from app.services.memory_service import MemoryService

logger = logging.getLogger(__name__)


def _run_background_memory_extraction(
    *,
    db_bind,
    ai_provider: AIProvider,
    user_id: str,
    user_message: str,
    assistant_message: str,
    collected_info: CollectedInformation,
) -> None:
    """Safely extract and persist long-term memories using an isolated DB session."""
    session = Session(bind=db_bind)
    try:
        extractor = MemoryExtractor(ai_provider)
        memory_service = MemoryService(session)
        extractor.extract_and_store(
            user_id=user_id,
            user_message=user_message,
            assistant_message=assistant_message,
            collected_info=collected_info,
            memory_service=memory_service,
        )
    except Exception as exc:
        logger.warning("Non-fatal memory extraction failure: %s", type(exc).__name__)
    finally:
        session.close()


class AIResponseService:
    """High-level orchestrator used by FastAPI chat and planning routes."""

    def __init__(
        self,
        db: Session,
        ai_provider: AIProvider | None = None,
    ) -> None:
        self.db = db
        self.ai_provider = ai_provider or AIProvider()
        self.conversation_service = ConversationService(db)
        self.memory_service = MemoryService(db)
        self.memory_retriever = MemoryRetriever()
        self.memory_extractor = MemoryExtractor(self.ai_provider)
        self.adaptive_engine = AdaptiveLearningEngine(db)
        self.placement_agent = PlacementAgent(self.ai_provider)
        self.planning_engine = PlanningEngine(self.ai_provider)

    def handle_chat_message(
        self,
        payload: ChatMessageRequest,
        *,
        user_id: str,
        background_tasks: BackgroundTasks | None = None,
    ) -> ChatMessageResponse:
        """Process a user chat turn with long-term memory retrieval and extraction."""
        effective_user_id = user_id

        if payload.conversation_id:
            conversation = self.conversation_service.get_conversation(
                payload.conversation_id,
                user_id=effective_user_id,
            )
            is_new = False
        else:
            conversation = self.conversation_service.create_conversation(user_id=effective_user_id)
            is_new = True

        history = self.conversation_service.get_history_for_agent(conversation)
        conv_info = self.conversation_service.parse_collected_info(conversation)
        existing_roadmap = self.conversation_service.parse_latest_roadmap(conversation)

        # Retrieve long-term memories & adaptive learning context scoped to effective_user_id
        retrieved_memory = self.memory_retriever.retrieve(
            user_id=effective_user_id,
            query=payload.message,
            memory_service=self.memory_service,
        )
        adaptive_context = self.adaptive_engine.build_adaptive_context_text(effective_user_id)
        latest_plan = (
            self.db.query(LearningPlanSnapshot)
            .filter(LearningPlanSnapshot.user_id == effective_user_id)
            .order_by(LearningPlanSnapshot.created_at.desc())
            .first()
        )
        seeded_info = merge_collected_information(retrieved_memory.seed_info, conv_info)
        has_long_term_memory = bool(
            retrieved_memory.memories
            or retrieved_memory.seed_info.target_role
            or retrieved_memory.seed_info.programming_language
            or adaptive_context
        )

        context_sections: list[str] = []
        if retrieved_memory.memories or retrieved_memory.seed_info.target_role:
            context_sections.append(retrieved_memory.context_text)
        if adaptive_context:
            context_sections.append(adaptive_context)
        if latest_plan is not None:
            context_sections.append(
                f"Previous Roadmap Snapshot: {latest_plan.roadmap_title} ({latest_plan.change_summary})"
            )
        combined_memory_context = "\n\n".join(context_sections)

        try:
            turn_result = self.placement_agent.process_turn(
                user_message=payload.message,
                history=history,
                existing_info=seeded_info,
                existing_roadmap=existing_roadmap,
                memory_context=combined_memory_context,
                has_long_term_memory=has_long_term_memory,
            )
        except Exception:
            if is_new:
                self.db.delete(conversation)
                self.db.commit()
            raise

        self.conversation_service.save_turn(
            conversation=conversation,
            user_message=payload.message,
            assistant_message=turn_result.message,
            intent=turn_result.intent,
            requires_clarification=turn_result.requires_clarification,
            collected_info=turn_result.collected_information,
            suggested_actions=turn_result.suggested_actions,
            roadmap=turn_result.roadmap,
        )

        if turn_result.roadmap is not None:
            self.db.add(
                LearningPlanSnapshot(
                    id=str(uuid4()),
                    user_id=effective_user_id,
                    roadmap_title=turn_result.roadmap.roadmap_title,
                    roadmap_json=turn_result.roadmap.model_dump_json(),
                    change_summary=turn_result.message[:300],
                    adaptation_reasons_json="[]",
                )
            )
            self.db.commit()

        # Schedule non-blocking memory extraction after response (or safe inline fallback)
        if background_tasks is not None:
            background_tasks.add_task(
                _run_background_memory_extraction,
                db_bind=self.db.get_bind(),
                ai_provider=self.ai_provider,
                user_id=effective_user_id,
                user_message=payload.message,
                assistant_message=turn_result.message,
                collected_info=turn_result.collected_information,
            )
        else:
            try:
                self.memory_extractor.extract_and_store(
                    user_id=effective_user_id,
                    user_message=payload.message,
                    assistant_message=turn_result.message,
                    collected_info=turn_result.collected_information,
                    memory_service=self.memory_service,
                )
            except Exception as exc:
                logger.warning("Non-fatal memory extraction failure: %s", type(exc).__name__)

        return ChatMessageResponse(
            conversation_id=conversation.id,
            message=turn_result.message,
            intent=turn_result.intent,
            requires_clarification=turn_result.requires_clarification,
            collected_information=turn_result.collected_information,
            roadmap=turn_result.roadmap,
            suggested_actions=turn_result.suggested_actions,
        )

    def get_conversation_history(
        self,
        conversation_id: str,
        *,
        user_id: str,
    ) -> ConversationHistoryResponse:
        """Return persisted conversation history for the given conversation ID."""
        return self.conversation_service.get_conversation_history_response(
            conversation_id,
            user_id=user_id,
        )

    def generate_direct_plan(
        self,
        payload: PlanningGenerateRequest,
        *,
        user_id: str,
    ) -> PlanningGenerateResponse:
        """Generate a validated roadmap using explicit inputs and optional user memory."""
        collected = CollectedInformation(
            career_objective=payload.goal,
            target_role=payload.goal,
            programming_language=payload.programming_language,
            skill_level=payload.skill_level,
            daily_study_hours=payload.daily_study_hours,
            target_date=payload.target_date,
        )

        context_parts: list[str] = []
        retrieved = self.memory_retriever.retrieve(
            user_id=user_id,
            query=payload.goal,
            memory_service=self.memory_service,
        )
        if retrieved.memories:
            context_parts.append(retrieved.context_text)
        adaptive_context = self.adaptive_engine.build_adaptive_context_text(user_id)
        if adaptive_context:
            context_parts.append(adaptive_context)

        combined_context = "\n\n".join(context_parts)
        result = self.planning_engine.generate_roadmap(
            collected_info=collected,
            goal_context=payload.goal,
            memory_context=combined_context,
            system_instruction_override=(
                ADAPTIVE_ROADMAP_INSTRUCTION if "Adaptive Learning Performance" in combined_context else None
            ),
        )
        self.db.add(
            LearningPlanSnapshot(
                id=str(uuid4()),
                user_id=user_id,
                roadmap_title=result.roadmap.roadmap_title,
                roadmap_json=result.roadmap.model_dump_json(),
                change_summary=result.message[:300],
                adaptation_reasons_json="[]",
            )
        )
        self.db.commit()
        return PlanningGenerateResponse(
            status="success",
            message=result.message,
            roadmap=result.roadmap,
            suggested_actions=result.suggested_actions,
        )
