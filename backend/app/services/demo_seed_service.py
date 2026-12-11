"""Repeatable Hackathon Demo Seed & Reset Service using real PrepMate AI logic."""

import json
from uuid import uuid4

from sqlalchemy.orm import Session

from app.agents.adaptive_learning_engine import AdaptiveLearningEngine
from app.models.learning import (
    LearningActivity,
    LearningFeedback,
    LearningPlanSnapshot,
    Quiz,
    QuizAnswer,
    QuizAttempt,
    QuizQuestion,
    TopicPerformance,
)
from app.models.memory import UserMemory
from app.schemas.common import CollectedInformation
from app.schemas.learning import (
    LearningFeedbackCreateRequest,
    QuizAnswerSubmission,
    QuizSubmitRequest,
)
from app.schemas.planning import PreparationRoadmap
from app.services.adaptive_recommendation_service import AdaptiveRecommendationService
from app.services.memory_service import MemoryService
from app.services.quiz_evaluation_service import QuizEvaluationService

DEMO_TAG = "[Demo]"
DEMO_SOURCE = "hackathon_demo"


class DemoSeedService:
    """Seeds and resets the repeatable 5-session Java Developer demo scenario for user_id."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.memory_service = MemoryService(db)
        self.quiz_evaluator = QuizEvaluationService(db)
        self.recommendation_service = AdaptiveRecommendationService(db)
        self.adaptive_engine = AdaptiveLearningEngine(db)

    def _create_and_evaluate_demo_quiz(
        self,
        *,
        user_id: str,
        title: str,
        topic: str,
        difficulty: str,
        correct_count: int,
        total_questions: int,
    ) -> None:
        """Create a real Quiz + QuizQuestion rows and score them via QuizEvaluationService."""
        quiz = Quiz(
            id=str(uuid4()),
            user_id=user_id,
            title=f"{DEMO_TAG} {title}",
            topic=topic,
            difficulty=difficulty,
            question_type="mcq",
            total_questions=total_questions,
        )
        self.db.add(quiz)

        questions: list[QuizQuestion] = []
        for idx in range(1, total_questions + 1):
            options = [
                f"{topic} Answer A{idx}",
                f"{topic} Answer B{idx}",
                f"{topic} Answer C{idx}",
                f"{topic} Answer D{idx}",
            ]
            q_rec = QuizQuestion(
                id=str(uuid4()),
                quiz_id=quiz.id,
                question_type="mcq",
                question_text=f"{DEMO_TAG} {topic} concept check #{idx} ({difficulty})",
                options_json=json.dumps(options),
                correct_answer=options[0],
                explanation=f"Sample demo explanation for {topic} question #{idx}.",
                difficulty=difficulty,
                topic=topic,
            )
            self.db.add(q_rec)
            questions.append(q_rec)

        self.db.commit()

        answers = [
            QuizAnswerSubmission(
                question_id=q.id,
                selected_answer=(
                    json.loads(q.options_json)[0]
                    if idx < correct_count
                    else json.loads(q.options_json)[1]
                ),
                time_taken=20,
            )
            for idx, q in enumerate(questions)
        ]

        self.quiz_evaluator.evaluate_quiz_attempt(
            user_id=user_id,
            quiz_id=quiz.id,
            payload=QuizSubmitRequest(answers=answers, time_taken=total_questions * 20),
        )

    def seed_demo_scenario(self, user_id: str) -> dict:
        """Reset any prior demo artifacts and seed the 4-session history ready for Session 5."""
        self.reset_demo_scenario(user_id)

        # Profile: Java Developer, Intermediate, 3 hrs/day
        self.memory_service.save_user_profile(
            user_id,
            collected_info=CollectedInformation(
                career_objective="Java Developer campus & product company placements",
                target_role="Java Developer",
                programming_language="Java",
                skill_level="intermediate",
                daily_study_hours=3.0,
                target_date="2027-01-15",
            ),
        )

        # Long-term demo memories
        self.memory_service.create_memory(
            user_id,
            category="career_goal",
            memory_key="demo_target_role",
            memory_value="Preparing for Java Developer placements (3 hours/day)",
            confidence=0.95,
            source=DEMO_SOURCE,
        )
        self.memory_service.create_memory(
            user_id,
            category="skills",
            memory_key="demo_primary_language",
            memory_value="Intermediate Java programmer focusing on DSA and backend",
            confidence=0.92,
            source=DEMO_SOURCE,
        )
        self.memory_service.create_memory(
            user_id,
            category="preferences",
            memory_key="demo_learning_style",
            memory_value="Prefers practical coding examples before advanced theory",
            confidence=0.90,
            source=DEMO_SOURCE,
        )

        # Session 1 Initial Roadmap Snapshot
        initial_roadmap = PreparationRoadmap(
            roadmap_title="[Demo] Initial Java Developer Roadmap",
            target_role="Java Developer",
            skill_level="intermediate",
            daily_study_hours=3.0,
            target_date="2027-01-15",
            summary="Initial balanced roadmap covering Java Basics, Strings, Arrays, and OOPS.",
            phases=[
                {
                    "phase_number": 1,
                    "phase_title": "Java Core & Strings",
                    "subjects": ["Java"],
                    "topics": ["Java Basics", "String Manipulation"],
                    "learning_objectives": ["Solidify Java fundamentals and string handling"],
                    "estimated_weeks": 2,
                    "daily_tasks": [
                        {
                            "task_id": "task-1",
                            "title": "Java Basics Refresher",
                            "subject": "Java",
                            "description": "Review types, control flow, and collections.",
                            "estimated_duration_minutes": 45,
                            "priority": "High",
                            "difficulty": "Easy",
                            "completion_status": "completed",
                        }
                    ],
                }
            ],
        )
        self.db.add(
            LearningPlanSnapshot(
                id=str(uuid4()),
                user_id=user_id,
                roadmap_title=initial_roadmap.roadmap_title,
                roadmap_json=initial_roadmap.model_dump_json(),
                change_summary="Initial Session 1 baseline roadmap.",
                adaptation_reasons_json="[]",
            )
        )
        self.db.commit()

        # Session 1 Quizzes: Java Basics (9/10 = 90%), String Manipulation (1/4 = 25%)
        self._create_and_evaluate_demo_quiz(
            user_id=user_id,
            title="Java Basics Diagnostic",
            topic="Java Basics",
            difficulty="intermediate",
            correct_count=9,
            total_questions=10,
        )
        self._create_and_evaluate_demo_quiz(
            user_id=user_id,
            title="String Manipulation Session 1",
            topic="String Manipulation",
            difficulty="intermediate",
            correct_count=1,
            total_questions=4,
        )

        # Session 2 Quiz: String Manipulation (7/20 = 35% -> weakness confirmed)
        self._create_and_evaluate_demo_quiz(
            user_id=user_id,
            title="String Manipulation Session 2",
            topic="String Manipulation",
            difficulty="intermediate",
            correct_count=7,
            total_questions=20,
        )

        # Session 3 Feedback: Repeated "Questions are too difficult" -> adaptive engine lowers difficulty
        self.recommendation_service.submit_feedback(
            user_id,
            LearningFeedbackCreateRequest(
                topic="String Manipulation",
                category="difficulty",
                feedback="[Demo] Questions are too difficult. Please provide simpler practical exercises.",
                difficulty_rating="too_difficult",
                confidence_rating=2,
            ),
        )
        self.recommendation_service.submit_feedback(
            user_id,
            LearningFeedbackCreateRequest(
                topic="String Manipulation",
                category="learning_style",
                feedback="[Demo] Need beginner practical string examples before medium drills.",
                difficulty_rating="too_difficult",
                confidence_rating=2,
            ),
        )

        # Session 4 Quiz: String Manipulation (3/4 = 75% at beginner -> shows clear improvement!)
        self._create_and_evaluate_demo_quiz(
            user_id=user_id,
            title="String Manipulation Session 4 Improvement",
            topic="String Manipulation",
            difficulty="beginner",
            correct_count=3,
            total_questions=4,
        )

        recs = self.adaptive_engine.update_learning_strategy(user_id)
        return {
            "status": "success",
            "message": "Hackathon demo history (Sessions 1–4) loaded for your user ID. Ready for Session 5 in AI Assistant or Learning Plans.",
            "learning_level": recs.learning_level,
            "recommended_difficulty": recs.difficulty_adjustment.recommended,
            "strong_topics": [t.topic for t in recs.strong_topics],
            "weak_topics": [t.topic for t in recs.weak_topics],
            "improving_topics": recs.improving_topics,
        }

    def reset_demo_scenario(self, user_id: str) -> dict:
        """Remove ONLY demo-tagged records for user_id without touching unrelated user data."""
        removed_counts = {
            "quizzes": 0,
            "memories": 0,
            "feedback": 0,
            "activities": 0,
            "snapshots": 0,
            "topic_performances": 0,
        }

        # 1. Delete demo quizzes (cascades QuizQuestion, QuizAttempt, QuizAnswer)
        demo_quizzes = (
            self.db.query(Quiz)
            .filter(Quiz.user_id == user_id, Quiz.title.like(f"{DEMO_TAG}%"))
            .all()
        )
        demo_topics_affected = {q.topic for q in demo_quizzes}
        for q in demo_quizzes:
            self.db.delete(q)
            removed_counts["quizzes"] += 1

        # 2. Delete demo memories (and adaptive/demo-tagged insights generated during demo)
        demo_memories = (
            self.db.query(UserMemory)
            .filter(
                UserMemory.user_id == user_id,
                (
                    UserMemory.source.in_([DEMO_SOURCE, "adaptive_learning_engine"])
                    | UserMemory.memory_value.like(f"%{DEMO_TAG}%")
                ),
            )
            .all()
        )
        for m in demo_memories:
            self.db.delete(m)
            removed_counts["memories"] += 1

        # 3. Delete demo-tagged feedback
        demo_feedback = (
            self.db.query(LearningFeedback)
            .filter(
                LearningFeedback.user_id == user_id,
                LearningFeedback.feedback.like(f"{DEMO_TAG}%"),
            )
            .all()
        )
        for fb in demo_feedback:
            self.db.delete(fb)
            removed_counts["feedback"] += 1

        # 4. Delete demo-tagged quiz/adaptive activities
        demo_activities = (
            self.db.query(LearningActivity)
            .filter(
                LearningActivity.user_id == user_id,
                (
                    LearningActivity.activity_title.like(f"%{DEMO_TAG}%")
                    | (LearningActivity.activity_type == "adaptive_practice")
                ),
            )
            .all()
        )
        for act in demo_activities:
            self.db.delete(act)
            removed_counts["activities"] += 1

        # 5. Delete demo roadmap snapshots
        demo_snapshots = (
            self.db.query(LearningPlanSnapshot)
            .filter(
                LearningPlanSnapshot.user_id == user_id,
                LearningPlanSnapshot.roadmap_title.like(f"{DEMO_TAG}%"),
            )
            .all()
        )
        for snap in demo_snapshots:
            self.db.delete(snap)
            removed_counts["snapshots"] += 1

        self.db.flush()

        # 6. Recompute or remove TopicPerformance ONLY for topics touched by deleted demo quizzes
        for topic_name in demo_topics_affected:
            remaining_attempts = (
                self.db.query(QuizAttempt)
                .join(Quiz, QuizAttempt.quiz_id == Quiz.id)
                .filter(QuizAttempt.user_id == user_id, Quiz.topic == topic_name)
                .all()
            )
            tp = (
                self.db.query(TopicPerformance)
                .filter(
                    TopicPerformance.user_id == user_id,
                    TopicPerformance.topic == topic_name,
                )
                .first()
            )
            if tp is not None and not remaining_attempts:
                self.db.delete(tp)
                removed_counts["topic_performances"] += 1

        self.db.commit()
        return {
            "status": "success",
            "message": "Hackathon demo data cleared. Any unrelated personal memories, conversations, or non-demo quizzes were preserved.",
            "removed": removed_counts,
        }
