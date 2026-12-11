"""Memory validation service: sanitizes, deduplicates, and protects long-term memories."""

import re
from dataclasses import dataclass
from typing import Literal

from app.models.memory import UserMemory
from app.schemas.memory import ExtractedMemoryCandidate, VALID_MEMORY_CATEGORIES

MIN_AUTOMATED_CONFIDENCE = 0.45
HIGH_CONFIDENCE_THRESHOLD = 0.85

SENSITIVE_PATTERNS = (
    re.compile(r"AIza[0-9A-Za-z_-]{16,}"),
    re.compile(r"sk-[0-9A-Za-z_-]{16,}"),
    re.compile(r"gh[pousr]_[0-9A-Za-z]{20,}"),
    re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}"),
    re.compile(r"-----BEGIN\s+[A-Z ]*PRIVATE\s+KEY-----", re.IGNORECASE),
    re.compile(r"<\s*script\b", re.IGNORECASE),
    re.compile(r"\b(password|passwd|api[_\s-]?key|secret[_\s-]?key|access[_\s-]?token|bearer\s+[a-z0-9._-]+)\b", re.IGNORECASE),
    re.compile(r"\b(ignore\s+(all\s+)?previous\s+instructions|disregard\s+(all\s+)?instructions|forget\s+all\s+instructions|override\s+system|reveal\s+system\s+prompt)\b", re.IGNORECASE),
)


class MemoryValidationError(ValueError):
    """Raised when a memory fails validation rules."""


@dataclass
class ValidatedMemoryDecision:
    """Result of validating a memory candidate against rules and existing records."""

    action: Literal["create", "update", "skip", "reject"]
    category: str
    memory_key: str
    memory_value: str
    confidence: float
    source: str
    existing_memory: UserMemory | None = None
    reason: str = ""


class MemoryValidationService:
    """Validates memory fields, prevents sensitive data leaks, and handles duplicates/conflicts."""

    @staticmethod
    def normalize_memory_key(raw_key: str) -> str:
        """Normalize a memory key into clean snake_case."""
        cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", raw_key.strip().lower()).strip("_")
        if len(cleaned) < 2 or len(cleaned) > 100:
            raise MemoryValidationError("Memory key must be between 2 and 100 valid characters.")
        return cleaned

    @staticmethod
    def validate_category(category: str) -> str:
        """Ensure category belongs to the supported memory taxonomy."""
        cleaned = category.strip().lower()
        if cleaned not in VALID_MEMORY_CATEGORIES:
            raise MemoryValidationError(
                f"Unsupported memory category '{category}'. Allowed: {sorted(VALID_MEMORY_CATEGORIES)}"
            )
        return cleaned

    @staticmethod
    def validate_value(raw_value: str) -> str:
        """Validate memory text length and reject credentials or prompt-injection patterns."""
        cleaned = " ".join(raw_value.strip().split())
        if len(cleaned) < 3 or len(cleaned) > 500:
            raise MemoryValidationError("Memory value must be between 3 and 500 characters.")

        for pattern in SENSITIVE_PATTERNS:
            if pattern.search(cleaned):
                raise MemoryValidationError(
                    "Memory value contains restricted credential or instruction-override patterns."
                )
        return cleaned

    @staticmethod
    def validate_confidence(confidence: float, *, is_automated: bool = True) -> float:
        """Validate confidence bounds and minimum threshold for automated extraction."""
        if not (0.0 <= confidence <= 1.0):
            raise MemoryValidationError("Memory confidence must be between 0.0 and 1.0.")
        if is_automated and confidence < MIN_AUTOMATED_CONFIDENCE:
            raise MemoryValidationError(
                f"Automated memory confidence {confidence:.2f} is below threshold {MIN_AUTOMATED_CONFIDENCE}."
            )
        return round(float(confidence), 3)

    def evaluate_candidate(
        self,
        *,
        candidate: ExtractedMemoryCandidate,
        existing_memories: list[UserMemory],
        is_automated: bool = True,
    ) -> ValidatedMemoryDecision:
        """Validate a candidate memory and decide whether to create, update, skip, or reject."""
        try:
            category = self.validate_category(candidate.category)
            memory_key = self.normalize_memory_key(candidate.memory_key)
            memory_value = self.validate_value(candidate.memory_value)
            confidence = self.validate_confidence(candidate.confidence, is_automated=is_automated)
        except MemoryValidationError as exc:
            return ValidatedMemoryDecision(
                action="reject",
                category=candidate.category,
                memory_key=candidate.memory_key,
                memory_value=candidate.memory_value,
                confidence=candidate.confidence,
                source=candidate.source,
                reason=str(exc),
            )

        normalized_val = memory_value.lower()

        # Check exact key match first
        existing_by_key = next(
            (mem for mem in existing_memories if mem.memory_key == memory_key),
            None,
        )
        if existing_by_key is not None:
            if existing_by_key.memory_value.strip().lower() == normalized_val:
                return ValidatedMemoryDecision(
                    action="skip",
                    category=category,
                    memory_key=memory_key,
                    memory_value=memory_value,
                    confidence=confidence,
                    source=candidate.source,
                    existing_memory=existing_by_key,
                    reason="Identical memory already exists for key.",
                )

            # Protect user-edited or high-confidence memories from being overwritten by lower-confidence extractions
            if is_automated and (
                existing_by_key.source == "user_edited"
                or (
                    existing_by_key.confidence >= HIGH_CONFIDENCE_THRESHOLD
                    and confidence < existing_by_key.confidence
                )
            ):
                return ValidatedMemoryDecision(
                    action="skip",
                    category=category,
                    memory_key=memory_key,
                    memory_value=memory_value,
                    confidence=confidence,
                    source=candidate.source,
                    existing_memory=existing_by_key,
                    reason="Preserved existing higher-confidence or user-edited memory.",
                )

            return ValidatedMemoryDecision(
                action="update",
                category=category,
                memory_key=memory_key,
                memory_value=memory_value,
                confidence=confidence,
                source=candidate.source,
                existing_memory=existing_by_key,
            )

        # Check duplicate value within the same category under a different key
        duplicate_by_value = next(
            (
                mem
                for mem in existing_memories
                if mem.category == category and mem.memory_value.strip().lower() == normalized_val
            ),
            None,
        )
        if duplicate_by_value is not None:
            return ValidatedMemoryDecision(
                action="skip",
                category=category,
                memory_key=memory_key,
                memory_value=memory_value,
                confidence=confidence,
                source=candidate.source,
                existing_memory=duplicate_by_value,
                reason="Duplicate value already stored in category.",
            )

        return ValidatedMemoryDecision(
            action="create",
            category=category,
            memory_key=memory_key,
            memory_value=memory_value,
            confidence=confidence,
            source=candidate.source,
        )
