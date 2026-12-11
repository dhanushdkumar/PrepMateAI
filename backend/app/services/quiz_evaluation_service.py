"""Backend Quiz Evaluation Service: scores submissions and updates topic mastery."""

import json
from collections import defaultdict
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.agents.adaptive_learning_engine import AdaptiveLearningEngine
from app.core.config import Settings, get_settings
from app.models.learning import (
    LearningActivity,
    Quiz,
    QuizAnswer,
    QuizAttempt,
    QuizQuestion,
    TopicPerformance,
)
from app.schemas.learning import (
    QuizHistoryItem,
    QuizHistoryResponse,
    QuizQuestionResultItem,
    QuizSubmitRequest,
    QuizSubmitResponse,
    TopicAccuracyItem,
)


class QuizNotFoundError(Exception):
    """Raised when a quiz does not exist or belongs to another user."""


class QuizAlreadySubmittedError(Exception):
    """Raised when a student attempts to submit the same quiz more than once."""


class QuizSubmissionValidationError(ValueError):
    """Raised when submitted quiz answers are malformed or invalid."""


class QuizEvaluationService:
    """Evaluates quiz answers strictly on the backend and triggers adaptive updates."""

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.adaptive_engine = AdaptiveLearningEngine(db, self.settings)

    def _get_owned_quiz(self, user_id: str, quiz_id: str) -> Quiz:
        quiz = (
            self.db.query(Quiz)
            .filter(Quiz.id == quiz_id, Quiz.user_id == user_id)
            .first()
        )
        if quiz is None:
            raise QuizNotFoundError(f"Quiz '{quiz_id}' was not found for this user.")
        return quiz

    @staticmethod
    def calculate_score(
        questions_by_id: dict[str, QuizQuestion],
        submitted_answers: list,
    ) -> tuple[int, list[tuple[QuizQuestion, str, bool, int]]]:
        """Deterministically evaluate submitted answers against stored correct answers."""
        seen_ids: set[str] = set()
        evaluated: list[tuple[QuizQuestion, str, bool, int]] = []
        score = 0

        for sub in submitted_answers:
            if sub.question_id in seen_ids:
                raise QuizSubmissionValidationError(
                    f"Duplicate answer submitted for question '{sub.question_id}'."
                )
            question = questions_by_id.get(sub.question_id)
            if question is None:
                raise QuizSubmissionValidationError(
                    f"Question '{sub.question_id}' does not belong to this quiz."
                )
            seen_ids.add(sub.question_id)

            is_correct = sub.selected_answer.strip() == question.correct_answer.strip()
            if is_correct:
                score += 1
            evaluated.append((question, sub.selected_answer.strip(), is_correct, sub.time_taken))

        if len(seen_ids) != len(questions_by_id):
            raise QuizSubmissionValidationError(
                f"Expected answers for all {len(questions_by_id)} questions, received {len(seen_ids)}."
            )

        return score, evaluated

    @staticmethod
    def calculate_topic_accuracy(
        evaluated: list[tuple[QuizQuestion, str, bool, int]],
    ) -> list[TopicAccuracyItem]:
        """Compute per-topic accuracy breakdown for the submitted attempt."""
        buckets: dict[str, dict[str, int]] = defaultdict(lambda: {"correct": 0, "total": 0})
        for question, _selected, is_correct, _t in evaluated:
            buckets[question.topic]["total"] += 1
            if is_correct:
                buckets[question.topic]["correct"] += 1

        breakdown: list[TopicAccuracyItem] = []
        for topic_name, counts in buckets.items():
            acc = round((counts["correct"] / counts["total"]) * 100.0, 1)
            breakdown.append(
                TopicAccuracyItem(
                    topic=topic_name,
                    correct=counts["correct"],
                    total=counts["total"],
                    accuracy=acc,
                )
            )
        return breakdown

    def update_topic_performance(
        self,
        *,
        user_id: str,
        evaluated: list[tuple[QuizQuestion, str, bool, int]],
        quiz_difficulty: str,
    ) -> list[str]:
        """Update cumulative and trend topic performance in SQLite."""
        grouped: dict[str, list[bool]] = defaultdict(list)
        for question, _selected, is_correct, _t in evaluated:
            grouped[question.topic].append(is_correct)

        weak_topics: list[str] = []
        now = datetime.now(timezone.utc)

        for topic_name, results in grouped.items():
            correct_in_attempt = sum(1 for r in results if r)
            total_in_attempt = len(results)
            attempt_accuracy = (correct_in_attempt / total_in_attempt) * 100.0

            record = (
                self.db.query(TopicPerformance)
                .filter(
                    TopicPerformance.user_id == user_id,
                    TopicPerformance.topic == topic_name,
                )
                .first()
            )

            if record is None:
                record = TopicPerformance(
                    id=str(uuid4()),
                    user_id=user_id,
                    topic=topic_name,
                    total_attempts=1,
                    total_questions_answered=total_in_attempt,
                    correct_answers=correct_in_attempt,
                    incorrect_answers=total_in_attempt - correct_in_attempt,
                    average_score=round(attempt_accuracy, 1),
                    recent_score=round(attempt_accuracy, 1),
                    previous_score=None,
                    trend_delta=0.0,
                    current_difficulty=quiz_difficulty,
                    mastery_score=AdaptiveLearningEngine.calculate_topic_mastery(
                        average_score=attempt_accuracy,
                        recent_score=attempt_accuracy,
                        total_attempts=1,
                    ),
                    last_practiced_at=now,
                )
                self.db.add(record)
            else:
                record.previous_score = record.recent_score
                record.recent_score = round(attempt_accuracy, 1)
                record.trend_delta = round(record.recent_score - record.previous_score, 1)
                record.total_attempts += 1
                record.total_questions_answered += total_in_attempt
                record.correct_answers += correct_in_attempt
                record.incorrect_answers += total_in_attempt - correct_in_attempt
                record.average_score = round(
                    (record.correct_answers / record.total_questions_answered) * 100.0,
                    1,
                )
                record.current_difficulty = quiz_difficulty
                record.mastery_score = AdaptiveLearningEngine.calculate_topic_mastery(
                    average_score=record.average_score,
                    recent_score=record.recent_score,
                    total_attempts=record.total_attempts,
                )
                record.last_practiced_at = now

            if record.average_score < self.settings.ADAPTIVE_WEAK_THRESHOLD:
                weak_topics.append(topic_name)

        self.db.flush()
        return weak_topics

    @staticmethod
    def generate_result_summary(
        *,
        score: int,
        total: int,
        percentage: float,
        weak_topics: list[str],
    ) -> str:
        """Create a clear factual summary of the quiz attempt."""
        base = f"You scored {score} out of {total} ({percentage:.1f}%)."
        if percentage >= 85.0:
            return f"{base} Strong mastery demonstrated across this quiz."
        if weak_topics:
            return f"{base} Focus areas identified for revision: {', '.join(weak_topics)}."
        return f"{base} Keep practicing to strengthen consistency and accuracy."

    def evaluate_quiz_attempt(
        self,
        *,
        user_id: str,
        quiz_id: str,
        payload: QuizSubmitRequest,
    ) -> QuizSubmitResponse:
        """Evaluate, persist, update topic stats, and trigger adaptive learning updates."""
        quiz = self._get_owned_quiz(user_id, quiz_id)
        existing_attempt = (
            self.db.query(QuizAttempt)
            .filter(QuizAttempt.quiz_id == quiz.id, QuizAttempt.user_id == user_id)
            .first()
        )
        if existing_attempt is not None:
            raise QuizAlreadySubmittedError(
                f"Quiz '{quiz_id}' has already been submitted and evaluated."
            )

        questions_by_id = {q.id: q for q in quiz.questions}

        score, evaluated = self.calculate_score(questions_by_id, payload.answers)
        total_questions = len(questions_by_id)
        percentage = round((score / total_questions) * 100.0, 1) if total_questions > 0 else 0.0
        total_time = payload.time_taken or sum(item[3] for item in evaluated)

        attempt = QuizAttempt(
            id=str(uuid4()),
            user_id=user_id,
            quiz_id=quiz.id,
            score=score,
            total_questions=total_questions,
            percentage=percentage,
            time_taken=total_time,
        )
        self.db.add(attempt)
        self.db.flush()

        question_results: list[QuizQuestionResultItem] = []
        for question, selected, is_correct, q_time in evaluated:
            ans = QuizAnswer(
                id=str(uuid4()),
                attempt_id=attempt.id,
                question_id=question.id,
                selected_answer=selected,
                is_correct=is_correct,
                time_taken=q_time,
            )
            self.db.add(ans)
            options = json.loads(question.options_json)
            question_results.append(
                QuizQuestionResultItem(
                    question_id=question.id,
                    question_text=question.question_text,
                    topic=question.topic,
                    difficulty=question.difficulty,
                    options=options,
                    selected_answer=selected,
                    correct_answer=question.correct_answer,
                    is_correct=is_correct,
                    explanation=question.explanation,
                )
            )

        topic_breakdown = self.calculate_topic_accuracy(evaluated)
        weak_topics = self.update_topic_performance(
            user_id=user_id,
            evaluated=evaluated,
            quiz_difficulty=quiz.difficulty,
        )

        # Log completed quiz as a learning activity
        now = datetime.now(timezone.utc)
        self.db.add(
            LearningActivity(
                id=str(uuid4()),
                user_id=user_id,
                activity_type="quiz",
                activity_title=f"Completed Quiz: {quiz.title} ({percentage:.0f}%)",
                topic=quiz.topic,
                difficulty=quiz.difficulty,
                status="completed",
                completion_percentage=100,
                time_spent=max(1, round(total_time / 60)),
                adaptive_reason=f"Evaluated score: {score}/{total_questions}",
                completed_at=now,
            )
        )
        self.db.commit()
        self.db.refresh(attempt)

        # Trigger adaptive analysis & update recommended strategy + long-term insights
        adaptive_report = self.adaptive_engine.update_learning_strategy(user_id)
        summary = self.generate_result_summary(
            score=score,
            total=total_questions,
            percentage=percentage,
            weak_topics=weak_topics,
        )

        return QuizSubmitResponse(
            attempt_id=attempt.id,
            quiz_id=quiz.id,
            quiz_title=quiz.title,
            score=score,
            total_questions=total_questions,
            percentage=percentage,
            time_taken=attempt.time_taken,
            attempted_at=attempt.attempted_at,
            summary=summary,
            topic_breakdown=topic_breakdown,
            weak_topics_identified=weak_topics,
            question_results=question_results,
            adaptive_update_note=adaptive_report.difficulty_adjustment.reason,
        )

    def get_quiz_history(self, user_id: str, limit: int = 30) -> QuizHistoryResponse:
        """Return past quiz attempts strictly scoped to user_id."""
        rows = (
            self.db.query(QuizAttempt, Quiz)
            .join(Quiz, QuizAttempt.quiz_id == Quiz.id)
            .filter(QuizAttempt.user_id == user_id)
            .order_by(QuizAttempt.attempted_at.desc())
            .limit(limit)
            .all()
        )
        items = [
            QuizHistoryItem(
                attempt_id=attempt.id,
                quiz_id=quiz.id,
                title=quiz.title,
                topic=quiz.topic,
                difficulty=quiz.difficulty,
                score=attempt.score,
                total_questions=attempt.total_questions,
                percentage=attempt.percentage,
                time_taken=attempt.time_taken,
                attempted_at=attempt.attempted_at,
            )
            for attempt, quiz in rows
        ]
        return QuizHistoryResponse(user_id=user_id, total=len(items), attempts=items)
