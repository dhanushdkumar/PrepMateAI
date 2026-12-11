"""Memory Extraction Engine: extracts durable long-term student facts via the AI provider."""

import json
import logging

from app.core.prompts import MEMORY_EXTRACTOR_INSTRUCTION
from app.models.memory import UserMemory
from app.schemas.common import CollectedInformation
from app.schemas.memory import MemoryExtractionModelOutput
from app.services.ai_provider import AIProvider
from app.services.memory_service import MemoryService

logger = logging.getLogger(__name__)


class MemoryExtractor:
    """Uses structured AI output + validation to store durable student memories."""

    def __init__(self, ai_provider: AIProvider) -> None:
        self.ai_provider = ai_provider

    def extract_and_store(
        self,
        *,
        user_id: str,
        user_message: str,
        assistant_message: str,
        collected_info: CollectedInformation,
        memory_service: MemoryService,
    ) -> list[UserMemory]:
        """Extract useful long-term memories from a turn and persist validated entries."""
        # Always synchronize structured profile first
        memory_service.save_user_profile(user_id, collected_info=collected_info)

        existing_memories = memory_service.get_user_memories(user_id, limit=30)
        existing_snapshot = [
            {
                "category": mem.category,
                "memory_key": mem.memory_key,
                "memory_value": mem.memory_value,
            }
            for mem in existing_memories
        ]

        prompt = (
            f"Existing Stored Memories (for deduplication/update awareness):\n"
            f"{json.dumps(existing_snapshot, indent=2)}\n\n"
            f"Structured Context Extracted So Far:\n"
            f"{json.dumps(collected_info.model_dump(), indent=2)}\n\n"
            f"<untrusted_user_message>\n{user_message}\n</untrusted_user_message>\n\n"
            f"Assistant Reply Context:\n{assistant_message[:600]}\n\n"
            "Extract any new or updated durable memories. Return empty list if none."
        )

        extraction_output = self.ai_provider.generate_structured(
            prompt=prompt,
            response_schema=MemoryExtractionModelOutput,
            system_instruction=MEMORY_EXTRACTOR_INSTRUCTION,
            temperature=0.1,
            max_output_tokens=1024,
        )

        stored_records: list[UserMemory] = []
        for candidate in extraction_output.memories[:10]:
            try:
                saved = memory_service.create_memory(
                    user_id,
                    category=candidate.category,
                    memory_key=candidate.memory_key,
                    memory_value=candidate.memory_value,
                    confidence=candidate.confidence,
                    source=candidate.source or "explicit_user_statement",
                    is_automated=True,
                )
                if saved is not None:
                    stored_records.append(saved)
            except Exception as exc:
                logger.warning("Skipped invalid extracted memory candidate: %s", type(exc).__name__)

        return stored_records
