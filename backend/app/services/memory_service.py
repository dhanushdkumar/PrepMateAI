"""User-scoped SQLite storage service for long-term memories and student profiles."""

from uuid import uuid4

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.memory import MemoryFeedback, UserMemory, UserProfile
from app.schemas.common import CollectedInformation
from app.schemas.memory import (
    ExtractedMemoryCandidate,
    MEMORY_CATEGORY_DEFINITIONS,
    MemoryItemResponse,
    MemorySummaryResponse,
    UserProfileResponse,
)
from app.services.memory_validation_service import (
    MemoryValidationError,
    MemoryValidationService,
)


class MemoryNotFoundError(Exception):
    """Raised when a memory does not exist or belongs to a different user."""

    def __init__(self, memory_id: str) -> None:
        super().__init__(f"Memory '{memory_id}' was not found for this user.")
        self.memory_id = memory_id


class MemoryService:
    """Manages user-scoped persistent memories, profiles, and memory feedback."""

    def __init__(
        self,
        db: Session,
        validation_service: MemoryValidationService | None = None,
    ) -> None:
        self.db = db
        self.validation_service = validation_service or MemoryValidationService()

    def get_user_memories(
        self,
        user_id: str,
        *,
        category: str | None = None,
        limit: int = 100,
    ) -> list[UserMemory]:
        """Return memories strictly scoped to user_id, ordered by most recently updated."""
        query = self.db.query(UserMemory).filter(UserMemory.user_id == user_id)
        if category:
            validated_category = self.validation_service.validate_category(category)
            query = query.filter(UserMemory.category == validated_category)
        return query.order_by(UserMemory.updated_at.desc()).limit(limit).all()

    def create_memory(
        self,
        user_id: str,
        *,
        category: str,
        memory_key: str,
        memory_value: str,
        confidence: float = 0.9,
        source: str = "explicit_user_statement",
        is_automated: bool = False,
    ) -> UserMemory | None:
        """Validate and persist a memory, updating safely if the same key already exists."""
        normalized_cat = category.strip().lower()
        normalized_key = memory_key.strip().lower()
        existing_memories = (
            self.db.query(UserMemory)
            .filter(
                UserMemory.user_id == user_id,
                or_(
                    UserMemory.memory_key == normalized_key,
                    UserMemory.category == normalized_cat,
                ),
            )
            .limit(100)
            .all()
        )
        candidate = ExtractedMemoryCandidate(
            category=category,
            memory_key=memory_key,
            memory_value=memory_value,
            confidence=confidence,
            source=source,
        )
        decision = self.validation_service.evaluate_candidate(
            candidate=candidate,
            existing_memories=existing_memories,
            is_automated=is_automated,
        )

        if decision.action == "reject":
            if not is_automated:
                raise MemoryValidationError(decision.reason)
            return None

        if decision.action == "skip":
            return decision.existing_memory

        if decision.action == "update" and decision.existing_memory is not None:
            existing = decision.existing_memory
            existing.category = decision.category
            existing.memory_value = decision.memory_value
            existing.confidence = decision.confidence
            existing.source = decision.source
            self.db.commit()
            self.db.refresh(existing)
            return existing

        new_memory = UserMemory(
            id=str(uuid4()),
            user_id=user_id,
            category=decision.category,
            memory_key=decision.memory_key,
            memory_value=decision.memory_value,
            confidence=decision.confidence,
            source=decision.source,
        )
        self.db.add(new_memory)
        self.db.commit()
        self.db.refresh(new_memory)
        return new_memory

    def update_memory(
        self,
        user_id: str,
        memory_id: str,
        *,
        memory_value: str,
        category: str | None = None,
        feedback_text: str | None = None,
    ) -> UserMemory:
        """Update a specific memory owned by user_id and record feedback history."""
        memory = (
            self.db.query(UserMemory)
            .filter(UserMemory.id == memory_id, UserMemory.user_id == user_id)
            .first()
        )
        if memory is None:
            raise MemoryNotFoundError(memory_id)

        validated_value = self.validation_service.validate_value(memory_value)
        if category is not None:
            memory.category = self.validation_service.validate_category(category)

        memory.memory_value = validated_value
        memory.confidence = 1.0
        memory.source = "user_edited"

        feedback = MemoryFeedback(
            id=str(uuid4()),
            user_id=user_id,
            memory_id=memory.id,
            feedback_type="correction",
            feedback_text=feedback_text.strip() if feedback_text else "Updated by student",
        )
        self.db.add(feedback)
        self.db.commit()
        self.db.refresh(memory)
        return memory

    def delete_memory(self, user_id: str, memory_id: str) -> int:
        """Delete a single memory strictly belonging to user_id."""
        memory = (
            self.db.query(UserMemory)
            .filter(UserMemory.id == memory_id, UserMemory.user_id == user_id)
            .first()
        )
        if memory is None:
            raise MemoryNotFoundError(memory_id)

        self.db.delete(memory)
        self.db.commit()
        return 1

    def delete_all_memories(self, user_id: str) -> int:
        """Delete all long-term memories (and feedback) belonging to user_id."""
        memories = self.db.query(UserMemory).filter(UserMemory.user_id == user_id).all()
        deleted_count = len(memories)
        for item in memories:
            self.db.delete(item)
        self.db.commit()
        return deleted_count

    def search_memories(self, user_id: str, query_text: str, *, limit: int = 10) -> list[UserMemory]:
        """Search a user's memories by keyword across key, value, and category."""
        cleaned = query_text.strip()
        if not cleaned:
            return self.get_user_memories(user_id, limit=limit)

        pattern = f"%{cleaned}%"
        return (
            self.db.query(UserMemory)
            .filter(
                UserMemory.user_id == user_id,
                or_(
                    UserMemory.memory_key.ilike(pattern),
                    UserMemory.memory_value.ilike(pattern),
                    UserMemory.category.ilike(pattern),
                ),
            )
            .order_by(UserMemory.confidence.desc(), UserMemory.updated_at.desc())
            .limit(limit)
            .all()
        )

    def get_user_profile(self, user_id: str) -> UserProfileResponse:
        """Return the persistent student profile for user_id (or empty defaults)."""
        profile = self.db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
        if profile is None:
            return UserProfileResponse(user_id=user_id)
        return UserProfileResponse(
            user_id=profile.user_id,
            full_name=profile.full_name,
            career_goal=profile.career_goal,
            target_role=profile.target_role,
            programming_language=profile.programming_language,
            skill_level=profile.skill_level,
            daily_study_hours=profile.daily_study_hours,
            target_date=profile.target_date,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
        )

    def save_user_profile(
        self,
        user_id: str,
        *,
        collected_info: CollectedInformation | None = None,
        full_name: str | None = None,
    ) -> UserProfile:
        """Create or merge non-empty profile fields for user_id."""
        profile = self.db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
        if profile is None:
            profile = UserProfile(id=str(uuid4()), user_id=user_id)
            self.db.add(profile)

        if full_name and full_name.strip():
            profile.full_name = full_name.strip()

        if collected_info is not None:
            if collected_info.career_objective:
                profile.career_goal = collected_info.career_objective
            if collected_info.target_role:
                profile.target_role = collected_info.target_role
            if collected_info.programming_language:
                profile.programming_language = collected_info.programming_language
            if collected_info.skill_level:
                profile.skill_level = collected_info.skill_level
            if collected_info.daily_study_hours is not None:
                profile.daily_study_hours = collected_info.daily_study_hours
            if collected_info.target_date:
                profile.target_date = collected_info.target_date

        self.db.commit()
        self.db.refresh(profile)
        return profile

    def get_memory_summary(self, user_id: str) -> MemorySummaryResponse:
        """Build a concise learning profile summary from stored profile and memories."""
        memories = self.get_user_memories(user_id, limit=200)
        profile = self.get_user_profile(user_id)

        category_counts = {item["id"]: 0 for item in MEMORY_CATEGORY_DEFINITIONS}
        highlights: dict[str, list[str]] = {
            "career_goal": [],
            "strengths": [],
            "weaknesses": [],
            "preferences": [],
        }

        for mem in memories:
            if mem.category in category_counts:
                category_counts[mem.category] += 1
            if mem.category in highlights and len(highlights[mem.category]) < 4:
                highlights[mem.category].append(mem.memory_value)

        parts: list[str] = []
        if profile.target_role:
            parts.append(f"Preparing for {profile.target_role}")
        if profile.programming_language:
            parts.append(f"using {profile.programming_language}")
        if profile.skill_level:
            parts.append(f"at {profile.skill_level} level")
        if profile.daily_study_hours is not None:
            parts.append(f"with {profile.daily_study_hours} hrs/day available")

        summary_sentences: list[str] = []
        if parts:
            summary_sentences.append(" ".join(parts) + ".")
        if highlights["weaknesses"]:
            summary_sentences.append(
                "Key focus areas / weaknesses: " + "; ".join(highlights["weaknesses"][:3]) + "."
            )
        if highlights["strengths"]:
            summary_sentences.append(
                "Identified strengths: " + "; ".join(highlights["strengths"][:3]) + "."
            )
        if highlights["preferences"]:
            summary_sentences.append(
                "Learning preferences: " + "; ".join(highlights["preferences"][:3]) + "."
            )

        summary_text = (
            " ".join(summary_sentences)
            if summary_sentences
            else "No long-term learning memories stored yet. Chat with PrepMate AI to build your personalized memory profile."
        )

        return MemorySummaryResponse(
            user_id=user_id,
            total_memories=len(memories),
            category_counts=category_counts,
            summary_text=summary_text,
            profile=profile,
            highlights=highlights,
        )

    @staticmethod
    def to_item_response(memory: UserMemory) -> MemoryItemResponse:
        """Convert ORM UserMemory into MemoryItemResponse."""
        return MemoryItemResponse(
            id=memory.id,
            user_id=memory.user_id,
            category=memory.category,  # type: ignore[arg-type]
            memory_key=memory.memory_key,
            memory_value=memory.memory_value,
            confidence=memory.confidence,
            source=memory.source,
            created_at=memory.created_at,
            updated_at=memory.updated_at,
        )
