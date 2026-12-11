"""Quiz Generation Engine: creates personalized placement quizzes via the AI provider."""

import json
from uuid import uuid4

from sqlalchemy.orm import Session

from app.agents.adaptive_learning_engine import AdaptiveLearningEngine
from app.agents.memory_retriever import MemoryRetriever
from app.agents.performance_analyzer import PerformanceAnalyzer
from app.core.prompts import QUIZ_GENERATOR_INSTRUCTION
from app.models.learning import Quiz, QuizQuestion
from app.schemas.learning import (
    DifficultyLevel,
    GeneratedQuizModelOutput,
    QuizGenerateRequest,
    QuizPublicResponse,
    QuizQuestionPublic,
)
from app.services.ai_provider import AIProvider
from app.services.memory_service import MemoryService


class QuizGenerator:
    """Generates validated, personalized quizzes tailored to student performance and goals."""

    def __init__(self, db: Session, ai_provider: AIProvider) -> None:
        self.db = db
        self.ai_provider = ai_provider
        self.memory_service = MemoryService(db)
        self.memory_retriever = MemoryRetriever()
        self.performance_analyzer = PerformanceAnalyzer(db)
        self.adaptive_engine = AdaptiveLearningEngine(db)

    def generate_quiz(self, *, user_id: str, payload: QuizGenerateRequest) -> QuizPublicResponse:
        """Generate, validate, store, and return a quiz without exposing correct answers."""
        retrieved_memory = self.memory_retriever.retrieve(
            user_id=user_id,
            query=payload.topic,
            memory_service=self.memory_service,
        )
        snapshot = self.performance_analyzer.analyze(user_id)

        difficulty_reason: str | None = None
        if payload.difficulty == "auto":
            adjustment = self.adaptive_engine.recommend_difficulty(snapshot, topic=payload.topic)
            target_difficulty: DifficultyLevel = adjustment.recommended
            difficulty_reason = adjustment.reason
        else:
            target_difficulty = payload.difficulty

        topic_perf = self.performance_analyzer.get_topic_detail(user_id, payload.topic)
        topic_perf_summary = (
            f"Previous attempts: {topic_perf.total_attempts}, Average score: {topic_perf.average_score}%, "
            f"Classification: {topic_perf.classification}"
            if topic_perf
            else "No prior quiz attempts for this topic."
        )

        recent_fb = [
            f"{fb.difficulty_rating}: {fb.feedback}"
            for fb in snapshot.recent_feedback[:4]
        ]

        prompt = (
            f"<stored_student_memory>\n{retrieved_memory.context_text}\n</stored_student_memory>\n\n"
            f"Quiz Request:\n"
            f"- Topic: {payload.topic}\n"
            f"- Target Difficulty: {target_difficulty}\n"
            f"- Question Type Preference: {payload.question_type}\n"
            f"- Number of Questions: {payload.num_questions}\n"
            f"- Prior Topic Performance: {topic_perf_summary}\n"
            f"- <untrusted_user_message>Recent Student Feedback: {recent_fb if recent_fb else 'None'}</untrusted_user_message>\n\n"
            "Generate the exact requested number of high-quality placement questions with 4 distinct "
            "options each, exact matching correct_answer, and clear explanation."
        )

        model_output = self.ai_provider.generate_structured(
            prompt=prompt,
            response_schema=GeneratedQuizModelOutput,
            system_instruction=QUIZ_GENERATOR_INSTRUCTION,
            temperature=0.35,
        )

        questions_to_save = model_output.questions[: payload.num_questions]
        quiz = Quiz(
            id=str(uuid4()),
            user_id=user_id,
            title=model_output.title.strip(),
            topic=payload.topic,
            difficulty=target_difficulty,
            question_type=payload.question_type,
            total_questions=len(questions_to_save),
        )
        self.db.add(quiz)

        public_questions: list[QuizQuestionPublic] = []
        for q_item in questions_to_save:
            q_record = QuizQuestion(
                id=str(uuid4()),
                quiz_id=quiz.id,
                question_type=q_item.question_type,
                question_text=q_item.question_text.strip(),
                options_json=json.dumps(q_item.options),
                correct_answer=q_item.correct_answer,
                explanation=q_item.explanation.strip(),
                difficulty=target_difficulty,
                topic=q_item.topic.strip() or payload.topic,
            )
            self.db.add(q_record)
            public_questions.append(
                QuizQuestionPublic(
                    id=q_record.id,
                    question_type=q_record.question_type,
                    question_text=q_record.question_text,
                    options=q_item.options,
                    difficulty=q_record.difficulty,
                    topic=q_record.topic,
                )
            )

        self.db.commit()
        self.db.refresh(quiz)

        return QuizPublicResponse(
            quiz_id=quiz.id,
            title=quiz.title,
            topic=quiz.topic,
            difficulty=quiz.difficulty,
            recommended_difficulty_reason=difficulty_reason,
            question_type=quiz.question_type,
            total_questions=quiz.total_questions,
            created_at=quiz.created_at,
            questions=public_questions,
        )
