"""Pydantic schemas for health-check responses."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response model for the API health-check endpoint."""

    status: str
    message: str
