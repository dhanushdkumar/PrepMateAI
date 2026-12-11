"""Deterministic Performance Analyzer for student quiz, topic, and activity metrics."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.learning import (
    LearningActivity,
    LearningFeedback,
    QuizAttempt,
    TopicPerformance,
)
from app.models.memory import UserProfile
from app.schemas.learning import (
    DifficultyLevel,
    OverallPerformanceResponse,
    TopicPerformanceItem,
)


@dataclass
class PerformanceSnapshot:
    """Internal deterministic analytics snapshot consumed by AdaptiveLearningEngine."""

    overall_accuracy: float
    total_quizzes_taken: int
    total_questions_answered: int
    total_time_spent_seconds: int
    task_completion_rate: float
    learning_level: DifficultyLevel
    all_topics: list[TopicPerformanceItem]
    strong_topics: list[TopicPerformanceItem]
    weak_topics: list[TopicPerformanceItem]
    improving_topics: list[TopicPerformanceItem]
    declining_topics: list[TopicPerformanceItem]
    recent_attempts: list[QuizAttempt]
    recent_feedback: list[LearningFeedback]
    profile: UserProfile | None


class PerformanceAnalyzer:
    """Computes transparent, deterministic learning performance metrics from SQLite."""

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()

    def _classify_topic(
        self,
        record: TopicPerformance,
    ) -> tuple[str, str]:
        """Classify topic strength and trend using minimum evidence thresholds."""
        has_enough_evidence = (
            record.total_questions_answered >= self.settings.ADAPTIVE_MIN_EVIDENCE_QUESTIONS
            or record.total_attempts >= 2
        )

        if not has_enough_evidence:
            classification = "provisional"
        elif record.average_score >= self.settings.ADAPTIVE_STRONG_THRESHOLD:
            classification = "strong"
        elif (
            record.average_score < self.settings.ADAPTIVE_WEAK_THRESHOLD
            or record.recent_score < self.settings.ADAPTIVE_WEAK_THRESHOLD
        ):
            classification = "weak"
        else:
            classification = "moderate"

        if record.previous_score is None or record.total_attempts < 2:
            trend_status = "insufficient_evidence"
        elif record.trend_delta >= 10.0:
            trend_status = "improving"
        elif record.trend_delta <= -10.0:
            trend_status = "declining"
        else:
            trend_status = "stable"

        return classification, trend_status

    def _to_topic_item(self, record: TopicPerformance) -> TopicPerformanceItem:
        classification, trend_status = self._classify_topic(record)
        return TopicPerformanceItem(
            topic=record.topic,
            total_attempts=record.total_attempts,
            total_questions_answered=record.total_questions_answered,
            correct_answers=record.correct_answers,
            incorrect_answers=record.incorrect_answers,
            average_score=round(record.average_score, 1),
            recent_score=round(record.recent_score, 1),
            previous_score=round(record.previous_score, 1) if record.previous_score is not None else None,
            trend_delta=round(record.trend_delta, 1),
            trend_status=trend_status,  # type: ignore[arg-type]
            classification=classification,  # type: ignore[arg-type]
            current_difficulty=record.current_difficulty,
            mastery_score=round(record.mastery_score, 1),
            last_practiced_at=record.last_practiced_at,
        )

    def _determine_initial_level(
        self,
        overall_accuracy: float,
        total_quizzes: int,
        profile: UserProfile | None,
    ) -> DifficultyLevel:
        if total_quizzes == 0:
            if profile and profile.skill_level:
                level = profile.skill_level.strip().lower()
                if level in ("beginner", "intermediate", "advanced"):
                    return level  # type: ignore[return-value]
            return "beginner"

        if overall_accuracy >= self.settings.ADAPTIVE_STRONG_THRESHOLD and total_quizzes >= 2:
            return "advanced"
        if overall_accuracy >= self.settings.ADAPTIVE_WEAK_THRESHOLD + 20.0:
            return "intermediate"
        return "beginner"

    def analyze(self, user_id: str) -> PerformanceSnapshot:
        """Compute full deterministic performance snapshot scoped strictly to user_id."""
        attempts = (
            self.db.query(QuizAttempt)
            .filter(QuizAttempt.user_id == user_id)
            .order_by(QuizAttempt.attempted_at.desc())
            .limit(50)
            .all()
        )
        topic_records = (
            self.db.query(TopicPerformance)
            .filter(TopicPerformance.user_id == user_id)
            .order_by(TopicPerformance.mastery_score.asc(), TopicPerformance.updated_at.desc())
            .all()
        )
        activities = (
            self.db.query(LearningActivity)
            .filter(LearningActivity.user_id == user_id)
            .all()
        )
        recent_feedback = (
            self.db.query(LearningFeedback)
            .filter(LearningFeedback.user_id == user_id)
            .order_by(LearningFeedback.created_at.desc())
            .limit(25)
            .all()
        )
        profile = self.db.query(UserProfile).filter(UserProfile.user_id == user_id).first()

        total_questions = sum(a.total_questions for a in attempts)
        total_correct = sum(a.score for a in attempts)
        overall_accuracy = round((total_correct / total_questions) * 100.0, 1) if total_questions > 0 else 0.0
        quiz_time = sum(a.time_taken for a in attempts)
        activity_time = sum(act.time_spent * 60 for act in activities if act.status == "completed")
        total_time_spent_seconds = quiz_time + activity_time

        completed_activities = sum(1 for act in activities if act.status == "completed")
        task_completion_rate = (
            round((completed_activities / len(activities)) * 100.0, 1) if activities else 0.0
        )

        all_topics = [self._to_topic_item(rec) for rec in topic_records]
        strong_topics = [t for t in all_topics if t.classification == "strong"]
        weak_topics = [t for t in all_topics if t.classification == "weak"]
        improving_topics = [t for t in all_topics if t.trend_status == "improving"]
        declining_topics = [t for t in all_topics if t.trend_status == "declining"]

        learning_level = self._determine_initial_level(overall_accuracy, len(attempts), profile)

        return PerformanceSnapshot(
            overall_accuracy=overall_accuracy,
            total_quizzes_taken=len(attempts),
            total_questions_answered=total_questions,
            total_time_spent_seconds=total_time_spent_seconds,
            task_completion_rate=task_completion_rate,
            learning_level=learning_level,
            all_topics=all_topics,
            strong_topics=strong_topics,
            weak_topics=weak_topics,
            improving_topics=improving_topics,
            declining_topics=declining_topics,
            recent_attempts=attempts,
            recent_feedback=recent_feedback,
            profile=profile,
        )

    def to_overall_response(self, user_id: str) -> OverallPerformanceResponse:
        """Convert PerformanceSnapshot into the public API response model."""
        snap = self.analyze(user_id)
        return OverallPerformanceResponse(
            user_id=user_id,
            overall_accuracy=snap.overall_accuracy,
            total_quizzes_taken=snap.total_quizzes_taken,
            total_questions_answered=snap.total_questions_answered,
            total_time_spent_seconds=snap.total_time_spent_seconds,
            task_completion_rate=snap.task_completion_rate,
            learning_level=snap.learning_level,
            strong_topics=snap.strong_topics,
            weak_topics=snap.weak_topics,
            improving_topics=snap.improving_topics,
            declining_topics=snap.declining_topics,
            all_topics=snap.all_topics,
        )

    def get_topic_detail(self, user_id: str, topic: str) -> TopicPerformanceItem | None:
        """Return deterministic performance details for a single topic."""
        cleaned = " ".join(topic.strip().split())
        record = (
            self.db.query(TopicPerformance)
            .filter(
                TopicPerformance.user_id == user_id,
                TopicPerformance.topic.ilike(cleaned),
            )
            .first()
        )
        if record is None:
            return None
        return self._to_topic_item(record)
