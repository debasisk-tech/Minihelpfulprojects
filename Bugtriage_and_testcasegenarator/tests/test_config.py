"""Tests for configuration loading and placeholder detection."""
from src.utils.config import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GROQ_MODEL,
    DEFAULT_LLM_PROVIDER,
    JiraConfig,
    get_gemini_api_key,
    get_gemini_model,
    get_groq_api_key,
    get_groq_model,
    get_llm_provider,
)


def test_jira_config_placeholder_is_not_configured():
    cfg = JiraConfig(
        base_url="https://your-domain.atlassian.net",
        email="your-email@example.com",
        api_token="your_jira_api_token_here",
        project_key="UI",
    )
    assert cfg.is_configured is False


def test_jira_config_valid_values():
    cfg = JiraConfig(
        base_url="https://example.atlassian.net",
        email="qa@example.com",
        api_token="real-token-value",
        project_key="UI",
    )
    assert cfg.is_configured is True


def test_llm_provider_default_and_override(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    assert get_llm_provider() == DEFAULT_LLM_PROVIDER
    assert get_llm_provider("gemini") == "gemini"
    assert get_llm_provider("unknown-provider") == DEFAULT_LLM_PROVIDER


def test_groq_api_key_override_and_placeholder(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "your_groq_api_key_here")
    assert get_groq_api_key() is None
    assert get_groq_api_key("custom-groq-key") == "custom-groq-key"


def test_groq_model_default_and_override(monkeypatch):
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    assert get_groq_model() == DEFAULT_GROQ_MODEL
    assert get_groq_model("llama-3.1-8b-instant") == "llama-3.1-8b-instant"


def test_gemini_api_key_override_and_placeholder(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "your_gemini_api_key_here")
    assert get_gemini_api_key() is None
    assert get_gemini_api_key("custom-gemini-key") == "custom-gemini-key"


def test_gemini_model_default_and_override(monkeypatch):
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    assert get_gemini_model() == DEFAULT_GEMINI_MODEL
    assert get_gemini_model("gemini-2.5-flash") == "gemini-2.5-flash"
