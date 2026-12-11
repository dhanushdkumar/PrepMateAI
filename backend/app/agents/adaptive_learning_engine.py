"""Adaptive Learning Engine: computes mastery, difficulty shifts, and strategy updates."""

from uuid import uuid4

from sqlalchemy.orm import Session

from app.agents.performance_analyzer import PerformanceAnalyzer, PerformanceSnapshot
from app.core.config import Settings, get_settings
from app.models.learning import LearningActivity, LearningFeedback, TopicPerformance
from app.schemas.learning import (
    AdaptiveRecommendationItem,
    AdaptiveRecommendationsResponse,
    DifficultyAdjustment,
    DifficultyLevel,
    StrategyInsightSummary,
    TopicBadge,
    TopicPerformanceItem,
)
from app.services.memory_service import MemoryService

DIFFICULTY_ORDER: tuple[DifficultyLevel, ...] = ("beginner", "intermediate", "advanced")


def _step_down(level: DifficultyLevel) -> DifficultyLevel:
    idx = DIFFICULTY_ORDER.index(level)
    return DIFFICULTY_ORDER[max(0, idx - 1)]


def _step_up(level: DifficultyLevel) -> DifficultyLevel:
    idx = DIFFICULTY_ORDER.index(level)
    return DIFFICULTY_ORDER[min(len(DIFFICULTY_ORDER) - 1, idx + 1)]


def _normalize_level(raw: str | None) -> DifficultyLevel:
    if raw and raw.strip().lower() in DIFFICULTY_ORDER:
        return raw.strip().lower()  # type: ignore[return-value]
    return "beginner"


class AdaptiveLearningEngine:
    """Central adaptive rules engine driving difficulty, topic focus, and strategy updates."""

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.performance_analyzer = PerformanceAnalyzer(db, self.settings)
        self.memory_service = MemoryService(db)

    @staticmethod
    def calculate_topic_mastery(
        *,
        average_score: float,
        recent_score: float,
        total_attempts: int,
    ) -> float:
        """Compute bounded mastery score weighting recent performance and practice consistency."""
        if total_attempts <= 0:
            return 0.0
        consistency_bonus = min(8.0, total_attempts * 2.0)
        weighted = (0.45 * average_score) + (0.55 * recent_score) + consistency_bonus
        return round(max(0.0, min(100.0, weighted)), 1)

    def determine_learning_level(self, snapshot: PerformanceSnapshot) -> DifficultyLevel:
        """Determine overall student learning level from verified performance & profile."""
        if snapshot.total_quizzes_taken == 0:
            return snapshot.learning_level

        if (
            snapshot.overall_accuracy >= self.settings.ADAPTIVE_STRONG_THRESHOLD
            and snapshot.total_quizzes_taken >= 2
        ):
            return "advanced"
        if snapshot.overall_accuracy >= self.settings.ADAPTIVE_WEAK_THRESHOLD + 20.0:
            return "intermediate"
        return "beginner"

    def recommend_difficulty(
        self,
        snapshot: PerformanceSnapshot,
        *,
        topic: str | None = None,
    ) -> DifficultyAdjustment:
        """Recommend next difficulty using configurable thresholds, evidence, and feedback."""
        target_perf: TopicPerformanceItem | None = None
        if topic:
            cleaned = topic.strip().lower()
            target_perf = next(
                (t for t in snapshot.all_topics if t.topic.lower() == cleaned),
                None,
            )

        previous_level: DifficultyLevel = (
            _normalize_level(target_perf.current_difficulty)
            if target_perf
            else _normalize_level(
                snapshot.profile.skill_level if snapshot.profile else snapshot.learning_level
            )
        )

        # Evaluate feedback evidence (matching topic or general)
        relevant_feedback = [
            fb
            for fb in snapshot.recent_feedback
            if not topic or not fb.topic or fb.topic.strip().lower() == topic.strip().lower()
        ]
        too_difficult_count = sum(
            1 for fb in relevant_feedback[:6] if fb.difficulty_rating == "too_difficult"
        )
        too_easy_count = sum(
            1 for fb in relevant_feedback[:6] if fb.difficulty_rating == "too_easy"
        )

        if target_perf is None and snapshot.total_quizzes_taken == 0:
            if too_difficult_count >= self.settings.ADAPTIVE_FEEDBACK_THRESHOLD:
                recommended = _step_down(previous_level)
                return DifficultyAdjustment(
                    previous=previous_level,
                    recommended=recommended,
                    reason="Repeated feedback indicated exercises feel too difficult; starting with foundational practice.",
                )
            return DifficultyAdjustment(
                previous=previous_level,
                recommended=previous_level,
                reason="Initial difficulty aligned with your current student profile.",
            )

        score_to_check = target_perf.average_score if target_perf else snapshot.overall_accuracy
        recent_score = target_perf.recent_score if target_perf else snapshot.overall_accuracy
        questions_count = (
            target_perf.total_questions_answered
            if target_perf
            else snapshot.total_questions_answered
        )
        attempts_count = target_perf.total_attempts if target_perf else snapshot.total_quizzes_taken
        has_evidence = (
            questions_count >= self.settings.ADAPTIVE_MIN_EVIDENCE_QUESTIONS
            or attempts_count >= 2
        )

        # Guard against sudden changes from a single poor or sparse attempt unless backed by feedback
        if not has_evidence and too_difficult_count < self.settings.ADAPTIVE_FEEDBACK_THRESHOLD:
            return DifficultyAdjustment(
                previous=previous_level,
                recommended=previous_level,
                reason="Collecting additional attempt evidence before adjusting difficulty.",
            )

        # Rule 1: Weak accuracy (< 40%) or repeated too-difficult feedback
        if (
            score_to_check < self.settings.ADAPTIVE_WEAK_THRESHOLD
            or too_difficult_count >= self.settings.ADAPTIVE_FEEDBACK_THRESHOLD
        ):
            recommended = _step_down(previous_level)
            if too_difficult_count >= self.settings.ADAPTIVE_FEEDBACK_THRESHOLD and score_to_check >= self.settings.ADAPTIVE_WEAK_THRESHOLD:
                reason = (
                    f"Repeated student feedback ({too_difficult_count} reports) noted questions felt too difficult; "
                    f"adjusting to {recommended} foundational exercises."
                )
            else:
                reason = (
                    f"Accuracy ({score_to_check:.0f}%) is below {self.settings.ADAPTIVE_WEAK_THRESHOLD:.0f}%; "
                    f"stepping down to {recommended} fundamentals to strengthen core concepts."
                )
            return DifficultyAdjustment(previous=previous_level, recommended=recommended, reason=reason)

        # Rule 2: Strong accuracy (>= 85%) or repeated too-easy feedback backed by solid performance (>= 70%)
        if score_to_check >= self.settings.ADAPTIVE_STRONG_THRESHOLD and recent_score >= self.settings.ADAPTIVE_GUIDED_MAX:
            recommended = _step_up(previous_level)
            return DifficultyAdjustment(
                previous=previous_level,
                recommended=recommended,
                reason=(
                    f"Consistent strong accuracy ({score_to_check:.0f}%) meets mastery threshold "
                    f"({self.settings.ADAPTIVE_STRONG_THRESHOLD:.0f}%); advancing to {recommended} challenges."
                ),
            )

        if (
            too_easy_count >= self.settings.ADAPTIVE_FEEDBACK_THRESHOLD
            and score_to_check >= (self.settings.ADAPTIVE_GUIDED_MAX + 1.0)
        ):
            recommended = _step_up(previous_level)
            return DifficultyAdjustment(
                previous=previous_level,
                recommended=recommended,
                reason=(
                    f"Repeated feedback indicated exercises were too easy alongside {score_to_check:.0f}% accuracy; "
                    f"increasing difficulty to {recommended}."
                ),
            )

        # Rule 3: Intermediate zone (70–84%) with clear improving trend
        if (
            score_to_check > self.settings.ADAPTIVE_GUIDED_MAX
            and target_perf is not None
            and target_perf.trend_status == "improving"
            and recent_score >= self.settings.ADAPTIVE_STRONG_THRESHOLD
        ):
            recommended = _step_up(previous_level)
            return DifficultyAdjustment(
                previous=previous_level,
                recommended=recommended,
                reason=(
                    f"Recent improvement (+{target_perf.trend_delta:.0f} pts, latest {recent_score:.0f}%) "
                    f"supports advancing difficulty to {recommended}."
                ),
            )

        # Rule 4: Guided zone (40–69%) or stable 70–84%
        return DifficultyAdjustment(
            previous=previous_level,
            recommended=previous_level,
            reason=(
                f"Current accuracy ({score_to_check:.0f}%) supports consolidating at {previous_level} "
                "difficulty with guided practice."
            ),
        )

    def identify_priority_topics(
        self,
        snapshot: PerformanceSnapshot,
    ) -> list[AdaptiveRecommendationItem]:
        """Prioritize weak, declining, moderate, and strong topics with explicit reasons."""
        recommendations: list[AdaptiveRecommendationItem] = []

        for topic_item in snapshot.all_topics:
            adj = self.recommend_difficulty(snapshot, topic=topic_item.topic)

            if topic_item.classification == "weak":
                recommendations.append(
                    AdaptiveRecommendationItem(
                        topic=topic_item.topic,
                        action="practice_fundamentals",
                        reason=(
                            f"Accuracy is {topic_item.average_score:.0f}% across {topic_item.total_questions_answered} "
                            "questions; foundational drills are prioritized."
                        ),
                        priority="high",
                        recommended_difficulty=adj.recommended,
                    )
                )
            elif topic_item.trend_status == "declining":
                recommendations.append(
                    AdaptiveRecommendationItem(
                        topic=topic_item.topic,
                        action="targeted_revision",
                        reason=(
                            f"Recent score dropped by {abs(topic_item.trend_delta):.0f}% "
                            f"(latest {topic_item.recent_score:.0f}%); quick revision recommended."
                        ),
                        priority="high",
                        recommended_difficulty=adj.recommended,
                    )
                )
            elif topic_item.classification == "moderate":
                action = (
                    "intermediate_practice"
                    if topic_item.average_score > self.settings.ADAPTIVE_GUIDED_MAX
                    else "guided_practice"
                )
                recommendations.append(
                    AdaptiveRecommendationItem(
                        topic=topic_item.topic,
                        action=action,
                        reason=(
                            f"Accuracy is {topic_item.average_score:.0f}%; guided practice will build consistency toward mastery."
                        ),
                        priority="medium",
                        recommended_difficulty=adj.recommended,
                    )
                )
            elif topic_item.classification == "strong":
                recommendations.append(
                    AdaptiveRecommendationItem(
                        topic=topic_item.topic,
                        action="advanced_challenge_or_revision",
                        reason=(
                            f"Strong mastery ({topic_item.average_score:.0f}%); shift to periodic revision or {adj.recommended} problems."
                        ),
                        priority="low",
                        recommended_difficulty=adj.recommended,
                    )
                )

        priority_order = {"high": 0, "medium": 1, "low": 2}
        recommendations.sort(key=lambda r: priority_order[r.priority])
        return recommendations

    def generate_adaptive_recommendations(
        self,
        user_id: str,
    ) -> AdaptiveRecommendationsResponse:
        """Build complete adaptive recommendations and explanation summary."""
        snapshot = self.performance_analyzer.analyze(user_id)
        learning_level = self.determine_learning_level(snapshot)
        difficulty_adjustment = self.recommend_difficulty(snapshot)
        recommendations = self.identify_priority_topics(snapshot)

        # Build transparent Observed / Learned / Changed / Why summary
        observed: list[str] = []
        learned: list[str] = []
        changed: list[str] = []

        if snapshot.total_quizzes_taken > 0:
            observed.append(
                f"Evaluated {snapshot.total_quizzes_taken} quiz attempt(s) with {snapshot.overall_accuracy:.0f}% overall accuracy."
            )
        else:
            observed.append("No quiz attempts recorded yet.")

        if snapshot.recent_feedback:
            latest_fb = snapshot.recent_feedback[0]
            observed.append(
                f"Latest student feedback ({latest_fb.difficulty_rating.replace('_', ' ')}): \"{latest_fb.feedback}\""
            )

        if snapshot.weak_topics:
            weak_names = ", ".join(t.topic for t in snapshot.weak_topics[:3])
            learned.append(f"Identified weak topic(s) needing attention: {weak_names}.")
        if snapshot.strong_topics:
            strong_names = ", ".join(t.topic for t in snapshot.strong_topics[:3])
            learned.append(f"Confirmed strong topic(s): {strong_names}.")
        if snapshot.improving_topics:
            learned.append(
                "Improving trend detected in: " + ", ".join(t.topic for t in snapshot.improving_topics[:3]) + "."
            )
        if not learned:
            learned.append("Collecting baseline topic mastery across initial study sessions.")

        if difficulty_adjustment.previous != difficulty_adjustment.recommended:
            changed.append(
                f"Adjusted recommended difficulty from {difficulty_adjustment.previous} to {difficulty_adjustment.recommended}."
            )
        if recommendations:
            top = recommendations[0]
            changed.append(f"Prioritized '{top.topic}' with action '{top.action.replace('_', ' ')}'.")
        if not changed:
            changed.append("Maintaining balanced introductory practice until more quiz evidence is collected.")

        overall_progress = (
            round(
                (0.6 * snapshot.overall_accuracy) + (0.4 * snapshot.task_completion_rate),
                1,
            )
            if (snapshot.total_quizzes_taken > 0 or snapshot.task_completion_rate > 0)
            else 0.0
        )

        return AdaptiveRecommendationsResponse(
            overall_progress=overall_progress,
            learning_level=learning_level,
            strong_topics=[
                TopicBadge(topic=t.topic, accuracy=t.average_score, mastery_score=t.mastery_score)
                for t in snapshot.strong_topics
            ],
            weak_topics=[
                TopicBadge(topic=t.topic, accuracy=t.average_score, mastery_score=t.mastery_score)
                for t in snapshot.weak_topics
            ],
            improving_topics=[t.topic for t in snapshot.improving_topics],
            declining_topics=[t.topic for t in snapshot.declining_topics],
            recommendations=recommendations,
            difficulty_adjustment=difficulty_adjustment,
            strategy_insights=StrategyInsightSummary(
                observed=observed,
                learned=learned,
                changed=changed,
                why=difficulty_adjustment.reason,
            ),
            recent_feedback_count=len(snapshot.recent_feedback),
        )

    def update_learning_strategy(self, user_id: str) -> AdaptiveRecommendationsResponse:
        """Persist adaptive activity recommendations and sync meaningful insights to UserMemory."""
        report = self.generate_adaptive_recommendations(user_id)

        # Ensure pending recommended activities reflect current priority topics
        existing_pending = {
            act.topic.lower()
            for act in self.db.query(LearningActivity)
            .filter(
                LearningActivity.user_id == user_id,
                LearningActivity.status == "pending",
            )
            .all()
        }

        for rec in report.recommendations[:3]:
            if rec.priority in ("high", "medium") and rec.topic.lower() not in existing_pending:
                title_prefix = (
                    "Foundational Practice"
                    if rec.recommended_difficulty == "beginner"
                    else "Guided Practice"
                    if rec.recommended_difficulty == "intermediate"
                    else "Advanced Drill"
                )
                activity = LearningActivity(
                    id=str(uuid4()),
                    user_id=user_id,
                    activity_type="adaptive_practice",
                    activity_title=f"{title_prefix}: {rec.topic}",
                    topic=rec.topic,
                    difficulty=rec.recommended_difficulty,
                    status="pending",
                    completion_percentage=0,
                    time_spent=0,
                    adaptive_reason=rec.reason,
                )
                self.db.add(activity)
                existing_pending.add(rec.topic.lower())

        self.db.commit()

        # Sync concise long-term insights to Milestone 4 MemoryService (without storing individual quiz scores)
        if report.weak_topics:
            weak_summary = ", ".join(t.topic for t in report.weak_topics[:4])
            self.memory_service.create_memory(
                user_id,
                category="weaknesses",
                memory_key="adaptive_weak_topics",
                memory_value=f"Consistently needs practice in: {weak_summary}",
                confidence=0.92,
                source="adaptive_learning_engine",
                is_automated=True,
            )

        if report.strong_topics:
            strong_summary = ", ".join(t.topic for t in report.strong_topics[:4])
            self.memory_service.create_memory(
                user_id,
                category="strengths",
                memory_key="adaptive_strong_topics",
                memory_value=f"Demonstrated strong proficiency in: {strong_summary}",
                confidence=0.92,
                source="adaptive_learning_engine",
                is_automated=True,
            )

        if report.difficulty_adjustment.previous != report.difficulty_adjustment.recommended:
            self.memory_service.create_memory(
                user_id,
                category="preferences",
                memory_key="recommended_difficulty_level",
                memory_value=(
                    f"Current adaptive difficulty level is {report.difficulty_adjustment.recommended}: "
                    f"{report.difficulty_adjustment.reason}"
                ),
                confidence=0.88,
                source="adaptive_learning_engine",
                is_automated=True,
            )

        if report.improving_topics:
            self.memory_service.create_memory(
                user_id,
                category="learning_history",
                memory_key="adaptive_improvement_trend",
                memory_value="Showing measurable improvement in: " + ", ".join(report.improving_topics[:4]),
                confidence=0.90,
                source="adaptive_learning_engine",
                is_automated=True,
            )

        return report

    def build_adaptive_context_text(self, user_id: str) -> str:
        """Build a concise factual context block for PlanningEngine and PlacementAgent."""
        snapshot = self.performance_analyzer.analyze(user_id)
        if snapshot.total_quizzes_taken == 0 and not snapshot.recent_feedback:
            return ""

        report = self.generate_adaptive_recommendations(user_id)
        lines = [
            "Adaptive Learning Performance & Feedback Summary (Computed from SQLite Records):",
            f"- Overall Quiz Accuracy: {snapshot.overall_accuracy:.1f}% across {snapshot.total_quizzes_taken} attempt(s)",
            f"- Computed Learning Level: {report.learning_level}",
            f"- Recommended Difficulty: {report.difficulty_adjustment.recommended} ({report.difficulty_adjustment.reason})",
        ]
        if report.strong_topics:
            lines.append(
                "- Strong Topics: "
                + ", ".join(f"{t.topic} ({t.accuracy:.0f}%)" for t in report.strong_topics)
            )
        if report.weak_topics:
            lines.append(
                "- Weak Topics Needing Attention: "
                + ", ".join(f"{t.topic} ({t.accuracy:.0f}%)" for t in report.weak_topics)
            )
        if report.improving_topics:
            lines.append("- Improving Topics: " + ", ".join(report.improving_topics))
        if report.declining_topics:
            lines.append("- Declining Topics: " + ", ".join(report.declining_topics))
        if snapshot.recent_feedback:
            fb_lines = [
                f"{fb.category} ({fb.difficulty_rating}, confidence {fb.confidence_rating}/5): {fb.feedback}"
                for fb in snapshot.recent_feedback[:4]
            ]
            lines.append("- Recent Student Feedback: " + " | ".join(fb_lines))

        return "\n".join(lines)
