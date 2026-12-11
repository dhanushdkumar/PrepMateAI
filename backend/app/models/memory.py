"""SQLAlchemy ORM models for PrepMate AI long-term user memory."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class UserProfile(Base):
    """Persistent structured student profile scoped to user_id."""

    __tablename__ = "user_profiles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(150), nullable=True, default=None)
    career_goal: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    target_role: Mapped[str | None] = mapped_column(String(150), nullable=True, default=None)
    programming_language: Mapped[str | None] = mapped_column(String(80), nullable=True, default=None)
    skill_level: Mapped[str | None] = mapped_column(String(64), nullable=True, default=None)
    daily_study_hours: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    target_date: Mapped[str | None] = mapped_column(String(64), nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class UserMemory(Base):
    """Persistent long-term memory entry scoped to user_id with unique key constraint."""

    __tablename__ = "user_memories"
    __table_args__ = (
        UniqueConstraint("user_id", "memory_key", name="uq_user_memory_user_key"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    memory_key: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    memory_value: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.85, nullable=False)
    source: Mapped[str] = mapped_column(String(64), default="explicit_user_statement", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    feedback_entries: Mapped[list["MemoryFeedback"]] = relationship(
        "MemoryFeedback",
        back_populates="memory",
        cascade="all, delete-orphan",
        order_by="MemoryFeedback.created_at",
    )


class MemoryFeedback(Base):
    """Audit trail of user corrections, confirmations, and feedback on memories."""

    __tablename__ = "memory_feedback"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    memory_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("user_memories.id", ondelete="CASCADE"), index=True, nullable=False
    )
    feedback_type: Mapped[str] = mapped_column(String(40), nullable=False)
    feedback_text: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    memory: Mapped[UserMemory] = relationship("UserMemory", back_populates="feedback_entries")
