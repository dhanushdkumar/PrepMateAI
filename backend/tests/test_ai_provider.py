"""Provider-level tests using mocked Groq SDK responses."""

from types import SimpleNamespace

import httpx
import pytest
from groq import APIStatusError
from pydantic import BaseModel

import app.services.ai_provider as ai_provider_module
from app.core.config import Settings
from app.services.ai_provider import (
    AIConfigError,
    AIInvalidResponseError,
    AINetworkError,
    AIProvider,
    AIProviderError,
)


class GreetingOutput(BaseModel):
    greeting: str


class FakeCompletions:
    def __init__(self, content: str | None = None, error: Exception | None = None) -> None:
        self.content = content
        self.error = error
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return SimpleNamespace(
            choices=[
                SimpleNamespace(message=SimpleNamespace(content=self.content))
            ]
        )


def _settings(**overrides) -> Settings:
    return Settings(
        GROQ_API_KEY="gsk-test-key",
        GROQ_MODEL="openai/gpt-oss-20b",
        **overrides,
    )


def test_groq_connection_setup_uses_backend_key_and_timeout(monkeypatch) -> None:
    captured: dict = {}
    completions = FakeCompletions(content="ready")

    class FakeGroq:
        def __init__(self, *, api_key: str, timeout: float) -> None:
            captured["api_key"] = api_key
            captured["timeout"] = timeout
            self.chat = SimpleNamespace(completions=completions)

    monkeypatch.setattr(ai_provider_module, "Groq", FakeGroq)
    provider = AIProvider(settings=_settings(AI_TIMEOUT_MS=12000))

    assert provider.generate_text("ping") == "ready"
    assert captured == {"api_key": "gsk-test-key", "timeout": 12}
    assert completions.calls[0]["model"] == "openai/gpt-oss-20b"


def test_text_generation_passes_prompt_and_system_instruction() -> None:
    completions = FakeCompletions(content="A plain-text response.")
    provider = AIProvider(
        settings=_settings(),
        client=SimpleNamespace(chat=SimpleNamespace(completions=completions)),
    )

    result = provider.generate_text(
        "Say hello",
        system_instruction="Be concise.",
        temperature=0.2,
        max_output_tokens=128,
    )

    assert result == "A plain-text response."
    assert completions.calls[0]["messages"] == [
        {"role": "system", "content": "Be concise."},
        {"role": "user", "content": "Say hello"},
    ]
    assert completions.calls[0]["temperature"] == 0.2
    assert completions.calls[0]["max_completion_tokens"] == 128
    assert "response_format" not in completions.calls[0]


def test_structured_generation_requests_json_and_validates_model() -> None:
    completions = FakeCompletions(content='{"greeting":"hello"}')
    provider = AIProvider(
        settings=_settings(),
        client=SimpleNamespace(chat=SimpleNamespace(completions=completions)),
    )

    result = provider.generate_structured(
        prompt="Respond with a greeting.",
        response_schema=GreetingOutput,
    )

    assert result == GreetingOutput(greeting="hello")
    request = completions.calls[0]
    assert request["response_format"] == {"type": "json_object"}
    assert "JSON Schema" in request["messages"][0]["content"]
    assert request["messages"][0]["content"].find('"greeting"') >= 0


def test_provider_timeout_is_mapped_without_exposing_credentials() -> None:
    completions = FakeCompletions(error=httpx.ReadTimeout("private provider details"))
    provider = AIProvider(
        settings=_settings(),
        client=SimpleNamespace(chat=SimpleNamespace(completions=completions)),
    )

    with pytest.raises(AINetworkError) as error:
        provider.generate_text("ping")

    assert error.value.status_code == 503
    assert "gsk-test-key" not in str(error.value)
    assert "private provider details" not in str(error.value)


@pytest.mark.parametrize(
    ("status_code", "expected_code", "expected_status"),
    [
        (401, "ai_auth_error", 502),
        (429, "ai_rate_limit", 429),
        (503, "ai_provider_unavailable", 503),
    ],
)
def test_provider_status_errors_are_normalized(
    status_code: int,
    expected_code: str,
    expected_status: int,
) -> None:
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    response = httpx.Response(status_code, request=request)
    completion_error = APIStatusError(
        "sensitive provider response",
        response=response,
        body={"secret": "must not leak"},
    )
    completions = FakeCompletions(error=completion_error)
    provider = AIProvider(
        settings=_settings(),
        client=SimpleNamespace(chat=SimpleNamespace(completions=completions)),
    )

    with pytest.raises(AIProviderError) as error:
        provider.generate_text("ping")

    assert error.value.error_code == expected_code
    assert error.value.status_code == expected_status
    assert "sensitive provider response" not in str(error.value)
    assert "must not leak" not in str(error.value)


def test_missing_groq_key_is_rejected_before_client_creation() -> None:
    provider = AIProvider(settings=Settings(GROQ_API_KEY=""))

    with pytest.raises(AIConfigError) as error:
        provider.generate_text("ping")

    assert error.value.status_code == 503
    assert "GROQ_API_KEY" in error.value.message
    assert "gsk" not in error.value.message


def test_empty_provider_content_is_rejected() -> None:
    completions = FakeCompletions(content=" ")
    provider = AIProvider(
        settings=_settings(),
        client=SimpleNamespace(chat=SimpleNamespace(completions=completions)),
    )

    with pytest.raises(AIInvalidResponseError):
        provider.generate_text("ping")
