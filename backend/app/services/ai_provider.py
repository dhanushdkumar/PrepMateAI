"""Centralized Groq-backed implementation of the provider-neutral AI contract."""

import json
from typing import Any, TypeVar

import httpx
from groq import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    Groq,
    RateLimitError,
)
from pydantic import BaseModel, ValidationError

from app.core.config import PLACEHOLDER_API_KEYS, Settings, get_settings
from app.services.ai_service import BaseAIService

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class AIProviderError(Exception):
    """Safe provider error suitable for API responses."""

    def __init__(self, message: str, error_code: str = "ai_provider_error", status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class AIConfigError(AIProviderError):
    """Raised when the provider credentials or model configuration are missing."""

    def __init__(self, message: str = "AI provider is not configured on the server.") -> None:
        super().__init__(message=message, error_code="ai_not_configured", status_code=503)


class AIAuthError(AIProviderError):
    """Raised when the provider rejects configured credentials."""

    def __init__(self, message: str = "AI service authentication failed. Verify server credentials.") -> None:
        super().__init__(message=message, error_code="ai_auth_error", status_code=502)


class AIRateLimitError(AIProviderError):
    """Raised when the provider rate limit is exceeded."""

    def __init__(self, message: str = "AI service is temporarily busy. Please try again shortly.") -> None:
        super().__init__(message=message, error_code="ai_rate_limit", status_code=429)


class AINetworkError(AIProviderError):
    """Raised when a request times out or cannot reach the provider."""

    def __init__(self, message: str = "Unable to reach the AI service right now. Please try again.") -> None:
        super().__init__(message=message, error_code="ai_network_error", status_code=503)


class AIInvalidResponseError(AIProviderError):
    """Raised when the provider returns empty or invalid structured output."""

    def __init__(self, message: str = "AI returned an invalid response format. Please try again.") -> None:
        super().__init__(message=message, error_code="ai_invalid_response", status_code=502)


def _strip_markdown_fences(raw_text: str) -> str:
    """Remove optional markdown fences around a JSON payload."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


class AIProvider(BaseAIService):
    """Owns the sole provider SDK client and normalizes its request/response behavior."""

    def __init__(self, settings: Settings | None = None, client: Any | None = None) -> None:
        self.settings = settings or get_settings()
        self._client = client

    def _get_client(self) -> Any:
        """Construct the Groq SDK client lazily, after validating backend credentials."""
        if self._client is not None:
            return self._client
        if self.settings.AI_PROVIDER != "groq":
            raise AIConfigError("Configured AI provider is unsupported.")

        api_key = self.settings.GROQ_API_KEY.strip()
        if api_key in PLACEHOLDER_API_KEYS:
            raise AIConfigError("Groq API key is not configured. Set GROQ_API_KEY in backend/.env.")

        self._client = Groq(
            api_key=api_key,
            timeout=self.settings.AI_TIMEOUT_MS / 1000,
        )
        return self._client

    def _invoke_model(
        self,
        *,
        prompt: str,
        system_instruction: str | None,
        temperature: float | None,
        max_output_tokens: int | None,
        json_mode: bool,
        response_schema: type[BaseModel] | None = None,
    ) -> str:
        client = self._get_client()
        system_content = system_instruction or ""
        if json_mode and response_schema is not None:
            schema_json = json.dumps(response_schema.model_json_schema(), ensure_ascii=True)
            schema_instruction = (
                "Return only a JSON object matching this JSON Schema. Do not include markdown "
                f"fences or text outside the JSON object:\n{schema_json}"
            )
            system_content = f"{system_content}\n\n{schema_instruction}".strip()

        messages = []
        if system_content:
            messages.append({"role": "system", "content": system_content})
        messages.append({"role": "user", "content": prompt})

        request: dict[str, Any] = {
            "model": self.settings.GROQ_MODEL,
            "messages": messages,
            "temperature": (
                temperature if temperature is not None else self.settings.AI_TEMPERATURE
            ),
            "max_completion_tokens": (
                max_output_tokens
                if max_output_tokens is not None
                else self.settings.AI_MAX_OUTPUT_TOKENS
            ),
        }
        if json_mode:
            request["response_format"] = {"type": "json_object"}

        try:
            response = client.chat.completions.create(**request)
        except (APITimeoutError, httpx.TimeoutException, TimeoutError) as exc:
            raise AINetworkError(
                "The AI service timed out while responding. Please try again."
            ) from exc
        except RateLimitError as exc:
            raise AIRateLimitError() from exc
        except AuthenticationError as exc:
            raise AIAuthError() from exc
        except APIStatusError as exc:
            if exc.status_code in (401, 403):
                raise AIAuthError() from exc
            if exc.status_code == 429:
                raise AIRateLimitError() from exc
            if exc.status_code >= 500:
                raise AIProviderError(
                    message="AI provider is temporarily unavailable. Please try again shortly.",
                    error_code="ai_provider_unavailable",
                    status_code=503,
                ) from exc
            raise AIProviderError(
                message="AI service rejected the request. Check model configuration and input.",
                error_code="ai_request_error",
                status_code=502,
            ) from exc
        except (APIConnectionError, httpx.HTTPError, ConnectionError, OSError) as exc:
            raise AINetworkError() from exc
        except APIError as exc:
            raise AIProviderError(
                message="AI service encountered an unexpected provider error.",
                error_code="ai_provider_error",
                status_code=502,
            ) from exc

        choices = getattr(response, "choices", None)
        content = None
        if choices:
            content = getattr(getattr(choices[0], "message", None), "content", None)
        if not isinstance(content, str) or not content.strip():
            raise AIInvalidResponseError("AI service returned an empty response.")
        return content

    def generate_text(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> str:
        """Generate plain text from the configured provider."""
        return self._invoke_model(
            prompt=prompt,
            system_instruction=system_instruction,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            json_mode=False,
        )

    def generate_structured(
        self,
        *,
        prompt: str,
        response_schema: type[SchemaT],
        system_instruction: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> SchemaT:
        """Generate JSON and validate it against the requested Pydantic model."""
        raw_text = self._invoke_model(
            prompt=prompt,
            system_instruction=system_instruction,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            json_mode=True,
            response_schema=response_schema,
        )
        cleaned = _strip_markdown_fences(raw_text)
        try:
            return response_schema.model_validate_json(cleaned)
        except (ValidationError, json.JSONDecodeError, ValueError) as exc:
            raise AIInvalidResponseError() from exc
