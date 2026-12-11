"""Shared Pydantic schemas for errors and collected student context."""

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Safe API error payload that avoids exposing internal details."""

    status: str = "error"
    error_code: str
    message: str


class CollectedInformation(BaseModel):
    """Structured student preparation context extracted across turns."""

    career_objective: str | None = Field(default=None)
    target_role: str | None = Field(default=None)
    programming_language: str | None = Field(default=None)
    skill_level: str | None = Field(default=None)
    interview_requirements: str | None = Field(default=None)
    daily_study_hours: float | None = Field(default=None)
    target_date: str | None = Field(default=None)
