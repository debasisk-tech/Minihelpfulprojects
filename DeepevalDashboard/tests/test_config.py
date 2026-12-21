"""Tests for configuration loading and placeholder detection."""
from src.utils.config import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GROQ_MODEL,
    DEFAULT_LLM_PROVIDER,
    DEFAULT_OPENAI_MODEL,
    get_confident_api_key,
    get_gemini_api_key,
    get_gemini_model,
    get_groq_api_key,
    get_groq_model,
    get_llm_provider,
    get_openai_api_key,
    get_openai_model,
)


def test_llm_provider_default_and_override(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    assert get_llm_provider() == DEFAULT_LLM_PROVIDER
    assert get_llm_provider("gemini") == "gemini"
    assert get_llm_provider("groq") == "groq"
    assert get_llm_provider("unknown-provider") == DEFAULT_LLM_PROVIDER


def test_openai_api_key_and_model(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "your_openai_api_key_here")
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    assert get_openai_api_key() is None
    assert get_openai_api_key("sk-test") == "sk-test"
    assert get_openai_model() == DEFAULT_OPENAI_MODEL
    assert get_openai_model("gpt-4.1-mini") == "gpt-4.1-mini"


def test_gemini_api_key_and_model(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "your_gemini_api_key_here")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    assert get_gemini_api_key() is None
    assert get_gemini_api_key("custom-gemini-key") == "custom-gemini-key"
    assert get_gemini_model() == DEFAULT_GEMINI_MODEL
    assert get_gemini_model("gemini-2.5-flash") == "gemini-2.5-flash"


def test_groq_api_key_and_model(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "your_groq_api_key_here")
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    assert get_groq_api_key() is None
    assert get_groq_api_key("custom-groq-key") == "custom-groq-key"
    assert get_groq_model() == DEFAULT_GROQ_MODEL
    assert get_groq_model("llama-3.1-8b-instant") == "llama-3.1-8b-instant"


def test_confident_api_key_placeholder(monkeypatch):
    monkeypatch.setenv("CONFIDENT_API_KEY", "your_confident_api_key_here")
    assert get_confident_api_key() is None
    assert get_confident_api_key("real-confident-key") == "real-confident-key"
