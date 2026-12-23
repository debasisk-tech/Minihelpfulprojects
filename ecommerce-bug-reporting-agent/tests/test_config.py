"""Tests for configuration loading and placeholder detection."""
from pathlib import Path

from src.utils.config import (
    DEFAULT_DATASET_PATH,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GROQ_MODEL,
    DEFAULT_LLM_PROVIDER,
    JiraConfig,
    get_dataset_path,
    get_gemini_api_key,
    get_gemini_model,
    get_groq_api_key,
    get_groq_model,
    get_jira_config,
    get_llm_provider,
)


def test_jira_config_placeholder_is_not_configured():
    cfg = JiraConfig(
        base_url="https://your-domain.atlassian.net",
        email="your-email@example.com",
        api_token="your_jira_api_token_here",
        project_key="MYNTRA",
    )
    assert cfg.is_configured is False


def test_jira_config_valid_values():
    cfg = JiraConfig(
        base_url="https://example.atlassian.net",
        email="qa@example.com",
        api_token="real-token-value",
        project_key="MYNTRA",
    )
    assert cfg.is_configured is True


def test_get_jira_config_custom_fields(monkeypatch):
    monkeypatch.setenv("JIRA_BASE_URL", "https://myntra-demo.atlassian.net/")
    monkeypatch.setenv("JIRA_EMAIL", "qa@myntra.example")
    monkeypatch.setenv("JIRA_API_TOKEN", "secret-token")
    monkeypatch.setenv("JIRA_PROJECT_KEY", "MYN")
    monkeypatch.setenv("JIRA_CF_ROOT_CAUSE", "customfield_10050")
    monkeypatch.delenv("JIRA_CF_MODULE", raising=False)

    cfg = get_jira_config()
    assert cfg.base_url == "https://myntra-demo.atlassian.net"
    assert cfg.project_key == "MYN"
    assert cfg.custom_fields["root_cause"] == "customfield_10050"
    assert "module" not in cfg.custom_fields


def test_get_dataset_path(monkeypatch, tmp_path):
    monkeypatch.delenv("BUG_DATASET_PATH", raising=False)
    assert get_dataset_path() == DEFAULT_DATASET_PATH
    assert get_dataset_path("data/custom.csv").name == "custom.csv"
    abs_csv = tmp_path / "abs.csv"
    assert get_dataset_path(abs_csv) == abs_csv


def test_llm_provider_default_and_override(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    assert get_llm_provider() == DEFAULT_LLM_PROVIDER
    assert get_llm_provider("gemini") == "gemini"
    assert get_llm_provider("unknown-provider") == DEFAULT_LLM_PROVIDER


def test_groq_api_key_and_model(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_your_groq_api_key_here")
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    assert get_groq_api_key() is None
    assert get_groq_api_key("custom-groq-key") == "custom-groq-key"
    assert get_groq_model() == DEFAULT_GROQ_MODEL
    assert get_groq_model("llama-3.1-8b-instant") == "llama-3.1-8b-instant"


def test_gemini_api_key_and_model(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "your_gemini_api_key_here")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    assert get_gemini_api_key() is None
    assert get_gemini_api_key("custom-gemini-key") == "custom-gemini-key"
    assert get_gemini_model() == DEFAULT_GEMINI_MODEL
    assert get_gemini_model("gemini-2.5-flash") == "gemini-2.5-flash"
