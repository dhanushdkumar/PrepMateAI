"""Pydantic schemas for AI chat conversations and structured agent outputs."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import CollectedInformation
from app.schemas.planning import PreparationRoadmap


class ChatMessageRequest(BaseModel):
    """Request payload for POST /api/chat/message."""

    conversation_id: str | None = Field(default=None, max_length=64)
    message: str = Field(..., min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def validate_message_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message must not be empty")
        return cleaned

    @field_validator("conversation_id")
    @classmethod
    def normalize_optional_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ChatMessageResponse(BaseModel):
    """Response payload for POST /api/chat/message."""

    conversation_id: str
    message: str
    intent: str
    requires_clarification: bool
    collected_information: CollectedInformation = Field(default_factory=CollectedInformation)
    roadmap: PreparationRoadmap | None = Field(default=None)
    suggested_actions: list[str] = Field(default_factory=list)


class ConversationMessageItem(BaseModel):
    """Serialized conversation message returned in history endpoints."""

    id: str
    role: Literal["user", "assistant"]
    content: str
    intent: str | None = None
    requires_clarification: bool = False
    suggested_actions: list[str] = Field(default_factory=list)
    roadmap: PreparationRoadmap | None = None
    created_at: datetime


class ConversationHistoryResponse(BaseModel):
    """Response payload for GET /api/chat/conversations/{conversation_id}."""

    conversation_id: str
    title: str
    collected_information: CollectedInformation
    latest_roadmap: PreparationRoadmap | None = None
    messages: list[ConversationMessageItem]


class GoalAnalysisModelOutput(BaseModel):
    """Structured LLM output for the Goal Analyzer step."""

    intent: str = Field(default="placement_preparation")
    is_placement_goal: bool = Field(default=True)
    has_sufficient_information: bool = Field(default=False)
    missing_fields: list[str] = Field(default_factory=list)
    collected_information: CollectedInformation = Field(default_factory=CollectedInformation)


class ClarificationModelOutput(BaseModel):
    """Structured LLM output for the Clarification Engine step."""

    message: str = Field(..., min_length=1)
    intent: str = Field(default="goal_clarification")
    requires_clarification: bool = Field(default=True)
    suggested_actions: list[str] = Field(default_factory=list)


class FollowUpModelOutput(BaseModel):
    """Structured LLM output for contextual follow-up guidance."""

    message: str = Field(..., min_length=1)
    intent: str = Field(default="follow_up_guidance")
    requires_clarification: bool = Field(default=False)
    suggested_actions: list[str] = Field(default_factory=list)
