"""Adaptive Recommendation & Learning Activity Service for PrepMate AI."""

import json
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.agents.adaptive_learning_engine import AdaptiveLearningEngine
from app.agents.memory_retriever import MemoryRetriever
from app.agents.performance_analyzer import PerformanceAnalyzer
from app.agents.planning_engine import PlanningEngine
from app.core.prompts import ADAPTIVE_ROADMAP_INSTRUCTION
from app.models.learning import LearningActivity, LearningFeedback, LearningPlanSnapshot
from app.schemas.common import CollectedInformation
from app.schemas.learning import (
    AdaptivePlanRequest,
    AdaptivePlanResponse,
    AdaptiveRecommendationsResponse,
    CompleteActivityResponse,
    LearningActivityItem,
    LearningActivityListResponse,
    LearningFeedbackCreateRequest,
    LearningFeedbackItem,
    LearningFeedbackResponse,
    OverallPerformanceResponse,
    TopicPerformanceItem,
)
from app.services.ai_provider import AIProvider
from app.services.memory_service import MemoryService


class TopicNotFoundError(Exception):
    """Raised when no performance records exist for a requested topic."""


class ActivityNotFoundError(Exception):
    """Raised when a learning activity does not exist or belongs to another user."""


class AdaptiveRecommendationService:
    """Coordinates performance analytics, feedback, activities, and adaptive roadmaps."""

    def __init__(
        self,
        db: Session,
        ai_provider: AIProvider | None = None,
    ) -> None:
        self.db = db
        self.ai_provider = ai_provider
        self.performance_analyzer = PerformanceAnalyzer(db)
        self.adaptive_engine = AdaptiveLearningEngine(db)
        self.memory_service = MemoryService(db)
        self.memory_retriever = MemoryRetriever()

    def get_recommendations(self, user_id: str) -> AdaptiveRecommendationsResponse:
        """Return deterministic adaptive recommendations and difficulty adjustments."""
        return self.adaptive_engine.generate_adaptive_recommendations(user_id)

    def get_overall_performance(self, user_id: str) -> OverallPerformanceResponse:
        """Return overall deterministic learning performance metrics."""
        return self.performance_analyzer.to_overall_response(user_id)

    def get_topic_performance(self, user_id: str, topic: str) -> TopicPerformanceItem:
        """Return deterministic performance details for a specific topic."""
        detail = self.performance_analyzer.get_topic_detail(user_id, topic)
        if detail is None:
            raise TopicNotFoundError(f"No performance records found for topic '{topic}'.")
        return detail

    def submit_feedback(
        self,
        user_id: str,
        payload: LearningFeedbackCreateRequest,
    ) -> LearningFeedbackResponse:
        """Persist student feedback, update strategy, and sync preference insights."""
        record = LearningFeedback(
            id=str(uuid4()),
            user_id=user_id,
            topic=payload.topic.strip() if payload.topic else None,
            category=payload.category,
            feedback=payload.feedback,
            difficulty_rating=payload.difficulty_rating,
            confidence_rating=payload.confidence_rating,
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)

        # Store durable preference/feedback insight in Milestone 4 memory only for clear patterns
        if payload.category in ("learning_style", "learning_pace") or payload.difficulty_rating != "just_right":
            mem_key = f"feedback_{payload.category}"
            self.memory_service.create_memory(
                user_id,
                category="feedback",
                memory_key=mem_key,
                memory_value=f"{payload.difficulty_rating.replace('_', ' ')}: {payload.feedback}",
                confidence=0.85,
                source="explicit_user_statement",
                is_automated=True,
            )

        updated_report = self.adaptive_engine.update_learning_strategy(user_id)
        return LearningFeedbackResponse(
            status="success",
            feedback_item=LearningFeedbackItem(
                id=record.id,
                user_id=record.user_id,
                topic=record.topic,
                category=record.category,
                feedback=record.feedback,
                difficulty_rating=record.difficulty_rating,
                confidence_rating=record.confidence_rating,
                created_at=record.created_at,
            ),
            strategy_note=updated_report.difficulty_adjustment.reason,
            recommended_difficulty=updated_report.difficulty_adjustment.recommended,
        )

    def get_activities(self, user_id: str, limit: int = 40) -> LearningActivityListResponse:
        """Return recommended and completed learning activities for user_id."""
        records = (
            self.db.query(LearningActivity)
            .filter(LearningActivity.user_id == user_id)
            .order_by(LearningActivity.created_at.desc())
            .limit(limit)
            .all()
        )
        items = [self._to_activity_item(item) for item in records]
        return LearningActivityListResponse(user_id=user_id, total=len(items), activities=items)

    def complete_activity(
        self,
        user_id: str,
        activity_id: str,
        *,
        time_spent: int = 20,
    ) -> CompleteActivityResponse:
        """Mark a learning activity owned by user_id as completed."""
        activity = (
            self.db.query(LearningActivity)
            .filter(LearningActivity.id == activity_id, LearningActivity.user_id == user_id)
            .first()
        )
        if activity is None:
            raise ActivityNotFoundError(f"Learning activity '{activity_id}' was not found.")

        activity.status = "completed"
        activity.completion_percentage = 100
        activity.time_spent = max(activity.time_spent, time_spent)
        activity.completed_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(activity)

        return CompleteActivityResponse(
            status="success",
            activity=self._to_activity_item(activity),
        )

    def generate_adaptive_roadmap(
        self,
        user_id: str,
        payload: AdaptivePlanRequest,
    ) -> AdaptivePlanResponse:
        """Generate an updated placement roadmap driven by memories, quiz stats, and feedback."""
        if self.ai_provider is None:
            self.ai_provider = AIProvider()

        profile = self.memory_service.get_user_profile(user_id)
        retrieved_memory = self.memory_retriever.retrieve(
            user_id=user_id,
            query=payload.goal or profile.target_role or "placement preparation plan",
            memory_service=self.memory_service,
        )
        recommendations = self.adaptive_engine.generate_adaptive_recommendations(user_id)
        adaptive_context = self.adaptive_engine.build_adaptive_context_text(user_id)

        previous_snapshot = (
            self.db.query(LearningPlanSnapshot)
            .filter(LearningPlanSnapshot.user_id == user_id)
            .order_by(LearningPlanSnapshot.created_at.desc())
            .first()
        )
        previous_summary = ""
        previous_title: str | None = None
        if previous_snapshot is not None:
            previous_title = previous_snapshot.roadmap_title
            previous_summary = (
                f"Previous Roadmap Title: {previous_snapshot.roadmap_title}\n"
                f"Previous Change Summary: {previous_snapshot.change_summary}"
            )

        collected = CollectedInformation(
            career_objective=payload.goal or profile.career_goal or "Placement preparation",
            target_role=payload.goal or profile.target_role or "Software Developer",
            programming_language=profile.programming_language,
            skill_level=recommendations.learning_level,
            daily_study_hours=payload.daily_study_hours or profile.daily_study_hours or 2.5,
            target_date=payload.target_date or profile.target_date,
        )

        combined_context_parts = [retrieved_memory.context_text]
        if adaptive_context:
            combined_context_parts.append(adaptive_context)
        if previous_summary:
            combined_context_parts.append(previous_summary)
        if payload.preserved_completed_tasks:
            combined_context_parts.append(
                "Completed Tasks to Preserve & Build Upon (do not regress): "
                + ", ".join(payload.preserved_completed_tasks[:15])
            )

        planning_engine = PlanningEngine(self.ai_provider)
        plan_output = planning_engine.generate_roadmap(
            collected_info=collected,
            goal_context=payload.goal or collected.career_objective or "Adaptive placement roadmap",
            memory_context="\n\n".join(combined_context_parts),
            system_instruction_override=ADAPTIVE_ROADMAP_INSTRUCTION,
        )

        adaptation_reasons: list[str] = list(recommendations.strategy_insights.changed)
        if recommendations.weak_topics:
            adaptation_reasons.append(
                "Prioritized weak topics: "
                + ", ".join(f"{t.topic} ({t.accuracy:.0f}%)" for t in recommendations.weak_topics)
            )
        if recommendations.strong_topics:
            adaptation_reasons.append(
                "Condensed strong topics to revision/advanced level: "
                + ", ".join(f"{t.topic} ({t.accuracy:.0f}%)" for t in recommendations.strong_topics)
            )
        if recommendations.difficulty_adjustment.reason:
            adaptation_reasons.append(recommendations.difficulty_adjustment.reason)

        change_summary = (
            f"Updated roadmap '{plan_output.roadmap.roadmap_title}' from '{previous_title}' "
            if previous_title
            else f"Created adaptive roadmap '{plan_output.roadmap.roadmap_title}' "
        ) + f"at {recommendations.learning_level} level ({recommendations.difficulty_adjustment.recommended} difficulty)."

        snapshot = LearningPlanSnapshot(
            id=str(uuid4()),
            user_id=user_id,
            roadmap_title=plan_output.roadmap.roadmap_title,
            roadmap_json=plan_output.roadmap.model_dump_json(),
            change_summary=change_summary,
            adaptation_reasons_json=json.dumps(adaptation_reasons),
        )
        self.db.add(snapshot)
        self.db.commit()

        return AdaptivePlanResponse(
            status="success",
            message=plan_output.message,
            roadmap=plan_output.roadmap,
            change_summary=change_summary,
            adaptation_reasons=adaptation_reasons,
            preserved_completed_tasks=payload.preserved_completed_tasks,
            previous_roadmap_title=previous_title,
        )

    @staticmethod
    def _to_activity_item(record: LearningActivity) -> LearningActivityItem:
        return LearningActivityItem(
            id=record.id,
            user_id=record.user_id,
            activity_type=record.activity_type,
            activity_title=record.activity_title,
            topic=record.topic,
            difficulty=record.difficulty,
            status=record.status,
            completion_percentage=record.completion_percentage,
            time_spent=record.time_spent,
            adaptive_reason=record.adaptive_reason,
            created_at=record.created_at,
            completed_at=record.completed_at,
        )
