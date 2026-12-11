"""Pydantic schemas for personalized preparation roadmaps and task generation."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class GeneratedTask(BaseModel):
    """Single actionable study task inside a learning phase."""

    task_id: str = Field(default="")
    title: str = Field(..., min_length=1)
    subject: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    estimated_duration_minutes: int = Field(..., ge=10, le=300)
    priority: Literal["High", "Medium", "Low"] = Field(default="Medium")
    difficulty: Literal["Easy", "Medium", "Hard"] = Field(default="Medium")
    completion_status: Literal["pending", "in-progress", "completed"] = Field(default="pending")


class LearningPhase(BaseModel):
    """Structured phase within a placement preparation roadmap."""

    phase_number: int = Field(..., ge=1)
    phase_title: str = Field(..., min_length=1)
    subjects: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    learning_objectives: list[str] = Field(default_factory=list)
    estimated_weeks: int = Field(..., ge=1, le=24)
    daily_tasks: list[GeneratedTask] = Field(default_factory=list)


class PreparationRoadmap(BaseModel):
    """Complete structured placement preparation roadmap."""

    roadmap_title: str = Field(..., min_length=1)
    target_role: str = Field(..., min_length=1)
    skill_level: str = Field(..., min_length=1)
    daily_study_hours: float = Field(..., gt=0, le=16)
    target_date: str | None = Field(default=None)
    summary: str = Field(..., min_length=1)
    phases: list[LearningPhase] = Field(..., min_length=1)


class RoadmapGenerationModelOutput(BaseModel):
    """Structured LLM output schema for roadmap + conversational summary."""

    message: str = Field(..., min_length=1)
    roadmap: PreparationRoadmap
    suggested_actions: list[str] = Field(default_factory=list)


class PlanningGenerateRequest(BaseModel):
    """Request payload for POST /api/planning/generate."""

    goal: str = Field(..., min_length=1, max_length=1000)
    skill_level: str = Field(default="beginner", min_length=1, max_length=64)
    daily_study_hours: float = Field(..., gt=0, le=16)
    target_date: str | None = Field(default=None, max_length=64)
    programming_language: str | None = Field(default=None, max_length=64)

    @field_validator("goal", "skill_level")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be empty or whitespace only")
        return cleaned


class PlanningGenerateResponse(BaseModel):
    """Response payload for POST /api/planning/generate."""

    status: str = "success"
    message: str
    roadmap: PreparationRoadmap
    suggested_actions: list[str] = Field(default_factory=list)
