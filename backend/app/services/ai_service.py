"""Provider-neutral contract for AI text and structured generation."""

from abc import ABC, abstractmethod
from typing import Any, TypeVar

from pydantic import BaseModel

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class BaseAIService(ABC):
    """Common contract implemented by configured AI providers."""

    @abstractmethod
    def generate_text(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> str:
        """Generate plain text for a prompt."""
        raise NotImplementedError

    @abstractmethod
    def generate_structured(
        self,
        *,
        prompt: str,
        response_schema: type[SchemaT],
        system_instruction: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> SchemaT:
        """Generate JSON and validate it against a Pydantic model."""
        raise NotImplementedError

    async def generate_response(
        self,
        prompt: str,
        context: dict[str, Any] | None = None,
    ) -> str:
        """Preserve the earlier async response interface for integrations."""
        system_instruction = context.get("system_instruction") if context else None
        return self.generate_text(prompt, system_instruction=system_instruction)
