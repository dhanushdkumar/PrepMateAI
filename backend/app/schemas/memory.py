"""Pydantic schemas for long-term user memory, profile, and extraction."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

MemoryCategory = Literal[
    "career_goal",
    "skills",
    "strengths",
    "weaknesses",
    "preferences",
    "study_habits",
    "feedback",
    "learning_history",
]

MEMORY_CATEGORY_DEFINITIONS: list[dict[str, str]] = [
    {
        "id": "career_goal",
        "label": "Career Goals",
        "description": "Target roles, placement objectives, and timeline milestones.",
    },
    {
        "id": "skills",
        "label": "Skills",
        "description": "Programming languages, frameworks, and technical proficiency levels.",
    },
    {
        "id": "strengths",
        "label": "Strengths",
        "description": "Topics and problem areas where the student performs confidently.",
    },
    {
        "id": "weaknesses",
        "label": "Weaknesses",
        "description": "Areas where the student struggles or needs extra practice.",
    },
    {
        "id": "preferences",
        "label": "Learning Preferences",
        "description": "Preferred explanation styles, practice formats, and study formats.",
    },
    {
        "id": "study_habits",
        "label": "Study Habits",
        "description": "Available daily study hours, schedules, and consistency routines.",
    },
    {
        "id": "feedback",
        "label": "Feedback",
        "description": "User corrections, preferences on pacing, and direct feedback.",
    },
    {
        "id": "learning_history",
        "label": "Learning History",
        "description": "Completed milestones, past roadmaps, and practice background.",
    },
]

VALID_MEMORY_CATEGORIES = frozenset(item["id"] for item in MEMORY_CATEGORY_DEFINITIONS)


class ExtractedMemoryCandidate(BaseModel):
    """Single candidate memory extracted by the MemoryExtractionEngine."""

    category: str = Field(..., min_length=1, max_length=40)
    memory_key: str = Field(..., min_length=1, max_length=100)
    memory_value: str = Field(..., min_length=1, max_length=500)
    confidence: float = Field(..., ge=0.0, le=1.0)
    source: str = Field(default="explicit_user_statement", max_length=64)


class MemoryExtractionModelOutput(BaseModel):
    """Structured output schema for long-term memory extraction."""

    memories: list[ExtractedMemoryCandidate] = Field(default_factory=list)


class MemoryCreateRequest(BaseModel):
    """Validated request model for storing a memory."""

    category: MemoryCategory
    memory_key: str = Field(..., min_length=2, max_length=100)
    memory_value: str = Field(..., min_length=3, max_length=500)
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    source: str = Field(default="explicit_user_statement", min_length=2, max_length=64)


class MemoryUpdateRequest(BaseModel):
    """Validated request model for PUT /api/memory/{memory_id}."""

    memory_value: str = Field(..., min_length=3, max_length=500)
    category: MemoryCategory | None = Field(default=None)
    feedback_text: str | None = Field(default=None, max_length=500)

    @field_validator("memory_value")
    @classmethod
    def validate_non_blank_value(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Memory value must be at least 3 characters long.")
        return cleaned


class MemoryItemResponse(BaseModel):
    """Serialized long-term memory record returned to clients."""

    id: str
    user_id: str
    category: MemoryCategory
    memory_key: str
    memory_value: str
    confidence: float
    source: str
    created_at: datetime
    updated_at: datetime


class MemoryListResponse(BaseModel):
    """Response payload for GET /api/memory."""

    user_id: str
    total: int
    memories: list[MemoryItemResponse]


class UserProfileResponse(BaseModel):
    """Response payload for GET /api/memory/profile."""

    user_id: str
    full_name: str | None = None
    career_goal: str | None = None
    target_role: str | None = None
    programming_language: str | None = None
    skill_level: str | None = None
    daily_study_hours: float | None = None
    target_date: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class MemorySummaryResponse(BaseModel):
    """Concise summary of the user's stored learning profile and memories."""

    user_id: str
    total_memories: int
    category_counts: dict[str, int]
    summary_text: str
    profile: UserProfileResponse
    highlights: dict[str, list[str]]


class MemoryCategoryInfo(BaseModel):
    """Metadata describing an available memory category."""

    id: str
    label: str
    description: str


class MemoryCategoriesResponse(BaseModel):
    """Response payload for GET /api/memory/categories."""

    categories: list[MemoryCategoryInfo]


class DeleteMemoryResponse(BaseModel):
    """Response payload for memory deletion operations."""

    status: str = "success"
    message: str
    deleted_count: int
