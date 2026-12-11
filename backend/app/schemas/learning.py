"""Pydantic schemas for adaptive quizzes, evaluation, performance, feedback, and plans."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.planning import PreparationRoadmap

DifficultyLevel = Literal["beginner", "intermediate", "advanced"]
QuestionType = Literal[
    "mcq",
    "programming_concept",
    "output_prediction",
    "debugging",
    "aptitude",
    "mixed",
]
DifficultyRating = Literal["too_difficult", "just_right", "too_easy"]
FeedbackCategory = Literal[
    "difficulty",
    "learning_pace",
    "question_quality",
    "learning_style",
    "confidence",
]


class GeneratedQuizQuestionModel(BaseModel):
    """Structured schema for a single generated quiz question."""

    question_type: Literal[
        "mcq",
        "programming_concept",
        "output_prediction",
        "debugging",
        "aptitude",
    ] = Field(default="mcq")
    question_text: str = Field(..., min_length=8)
    options: list[str] = Field(..., min_length=4, max_length=4)
    correct_answer: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=5)
    difficulty: DifficultyLevel = Field(default="beginner")
    topic: str = Field(..., min_length=2)

    @model_validator(mode="after")
    def validate_options_and_answer(self) -> "GeneratedQuizQuestionModel":
        cleaned_options = [opt.strip() for opt in self.options if opt and opt.strip()]
        if len(cleaned_options) != 4 or len(set(cleaned_options)) != 4:
            raise ValueError("Each question must contain 4 distinct non-empty options.")
        self.options = cleaned_options

        answer = self.correct_answer.strip()
        if answer in cleaned_options:
            self.correct_answer = answer
            return self

        lower_map = {opt.lower(): opt for opt in cleaned_options}
        if answer.lower() in lower_map:
            self.correct_answer = lower_map[answer.lower()]
            return self

        raise ValueError("correct_answer must match one of the 4 options.")


class GeneratedQuizModelOutput(BaseModel):
    """Structured schema for a generated quiz."""

    title: str = Field(..., min_length=3)
    questions: list[GeneratedQuizQuestionModel] = Field(..., min_length=1, max_length=15)


class QuizGenerateRequest(BaseModel):
    """Request payload for POST /api/learning/quiz/generate."""

    topic: str = Field(..., min_length=2, max_length=120)
    difficulty: Literal["auto", "beginner", "intermediate", "advanced"] = Field(default="auto")
    question_type: QuestionType = Field(default="mixed")
    num_questions: int = Field(default=5, ge=1, le=10)

    @field_validator("topic")
    @classmethod
    def clean_topic(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Topic must be at least 2 characters.")
        return cleaned


class QuizQuestionPublic(BaseModel):
    """Quiz question sent to the student BEFORE submission (no correct_answer)."""

    id: str
    question_type: str
    question_text: str
    options: list[str]
    difficulty: str
    topic: str


class QuizPublicResponse(BaseModel):
    """Response payload for POST /api/learning/quiz/generate."""

    quiz_id: str
    title: str
    topic: str
    difficulty: str
    recommended_difficulty_reason: str | None = None
    question_type: str
    total_questions: int
    created_at: datetime
    questions: list[QuizQuestionPublic]


class QuizAnswerSubmission(BaseModel):
    """Single answer submitted by the student."""

    question_id: str = Field(..., min_length=1, max_length=64)
    selected_answer: str = Field(..., min_length=1, max_length=1000)
    time_taken: int = Field(default=0, ge=0, le=3600)


class QuizSubmitRequest(BaseModel):
    """Request payload for POST /api/learning/quiz/{quiz_id}/submit."""

    answers: list[QuizAnswerSubmission] = Field(..., min_length=1)
    time_taken: int = Field(default=0, ge=0, le=14400)


class QuizQuestionResultItem(BaseModel):
    """Evaluated result for an individual question (exposed only after submission)."""

    question_id: str
    question_text: str
    topic: str
    difficulty: str
    options: list[str]
    selected_answer: str
    correct_answer: str
    is_correct: bool
    explanation: str


class TopicAccuracyItem(BaseModel):
    """Topic-level accuracy breakdown from a quiz attempt."""

    topic: str
    correct: int
    total: int
    accuracy: float


class QuizSubmitResponse(BaseModel):
    """Backend-evaluated quiz attempt response."""

    attempt_id: str
    quiz_id: str
    quiz_title: str
    score: int
    total_questions: int
    percentage: float
    time_taken: int
    attempted_at: datetime
    summary: str
    topic_breakdown: list[TopicAccuracyItem]
    weak_topics_identified: list[str]
    question_results: list[QuizQuestionResultItem]
    adaptive_update_note: str


class QuizHistoryItem(BaseModel):
    """Summary entry for a past quiz attempt."""

    attempt_id: str
    quiz_id: str
    title: str
    topic: str
    difficulty: str
    score: int
    total_questions: int
    percentage: float
    time_taken: int
    attempted_at: datetime


class QuizHistoryResponse(BaseModel):
    """Response payload for GET /api/learning/quiz/history."""

    user_id: str
    total: int
    attempts: list[QuizHistoryItem]


class TopicPerformanceItem(BaseModel):
    """Detailed deterministic topic performance record."""

    topic: str
    total_attempts: int
    total_questions_answered: int
    correct_answers: int
    incorrect_answers: int
    average_score: float
    recent_score: float
    previous_score: float | None = None
    trend_delta: float
    trend_status: Literal["improving", "declining", "stable", "insufficient_evidence"]
    classification: Literal["strong", "moderate", "weak", "provisional"]
    current_difficulty: str
    mastery_score: float
    last_practiced_at: datetime


class OverallPerformanceResponse(BaseModel):
    """Response payload for GET /api/learning/performance."""

    user_id: str
    overall_accuracy: float
    total_quizzes_taken: int
    total_questions_answered: int
    total_time_spent_seconds: int
    task_completion_rate: float
    learning_level: DifficultyLevel
    strong_topics: list[TopicPerformanceItem]
    weak_topics: list[TopicPerformanceItem]
    improving_topics: list[TopicPerformanceItem]
    declining_topics: list[TopicPerformanceItem]
    all_topics: list[TopicPerformanceItem]


class LearningFeedbackCreateRequest(BaseModel):
    """Request payload for POST /api/learning/feedback."""

    topic: str | None = Field(default=None, max_length=120)
    category: FeedbackCategory = Field(default="difficulty")
    feedback: str = Field(..., min_length=3, max_length=1000)
    difficulty_rating: DifficultyRating = Field(default="just_right")
    confidence_rating: int = Field(default=3, ge=1, le=5)

    @field_validator("feedback")
    @classmethod
    def validate_feedback_not_blank(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 3:
            raise ValueError("Feedback must be at least 3 characters long.")
        return cleaned


class LearningFeedbackItem(BaseModel):
    """Stored learning feedback item."""

    id: str
    user_id: str
    topic: str | None = None
    category: str
    feedback: str
    difficulty_rating: str
    confidence_rating: int
    created_at: datetime


class LearningFeedbackResponse(BaseModel):
    """Response payload after submitting student feedback."""

    status: str = "success"
    feedback_item: LearningFeedbackItem
    strategy_note: str
    recommended_difficulty: DifficultyLevel


class LearningActivityItem(BaseModel):
    """Stored recommended or completed learning activity."""

    id: str
    user_id: str
    activity_type: str
    activity_title: str
    topic: str
    difficulty: str
    status: str
    completion_percentage: int
    time_spent: int
    adaptive_reason: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class LearningActivityListResponse(BaseModel):
    """Response payload for GET /api/learning/activities."""

    user_id: str
    total: int
    activities: list[LearningActivityItem]


class CompleteActivityRequest(BaseModel):
    """Optional payload when completing an activity."""

    time_spent: int = Field(default=20, ge=0, le=600)


class CompleteActivityResponse(BaseModel):
    """Response payload for POST /api/learning/activities/{activity_id}/complete."""

    status: str = "success"
    activity: LearningActivityItem


class TopicBadge(BaseModel):
    """Topic and accuracy summary used in adaptive recommendations."""

    topic: str
    accuracy: float
    mastery_score: float


class AdaptiveRecommendationItem(BaseModel):
    """Single actionable recommendation explaining why the strategy changed."""

    topic: str
    action: str
    reason: str
    priority: Literal["high", "medium", "low"]
    recommended_difficulty: DifficultyLevel


class DifficultyAdjustment(BaseModel):
    """Explains previous vs. recommended difficulty level."""

    previous: DifficultyLevel
    recommended: DifficultyLevel
    reason: str


class StrategyInsightSummary(BaseModel):
    """Transparent explanation of what the AI observed, learned, and changed."""

    observed: list[str]
    learned: list[str]
    changed: list[str]
    why: str


class AdaptiveRecommendationsResponse(BaseModel):
    """Response payload for GET /api/learning/recommendations."""

    overall_progress: float
    learning_level: DifficultyLevel
    strong_topics: list[TopicBadge]
    weak_topics: list[TopicBadge]
    improving_topics: list[str]
    declining_topics: list[str]
    recommendations: list[AdaptiveRecommendationItem]
    difficulty_adjustment: DifficultyAdjustment
    strategy_insights: StrategyInsightSummary
    recent_feedback_count: int


class AdaptivePlanRequest(BaseModel):
    """Request payload for POST /api/learning/plan/adapt."""

    goal: str | None = Field(default=None, max_length=500)
    daily_study_hours: float | None = Field(default=None, gt=0, le=16)
    target_date: str | None = Field(default=None, max_length=64)
    preserved_completed_tasks: list[str] = Field(default_factory=list)


class AdaptivePlanResponse(BaseModel):
    """Response payload for POST /api/learning/plan/adapt."""

    status: str = "success"
    message: str
    roadmap: PreparationRoadmap
    change_summary: str
    adaptation_reasons: list[str]
    preserved_completed_tasks: list[str]
    previous_roadmap_title: str | None = None
