"""Configuration and environment management for ecommerce-bug-reporting-agent."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
DEFAULT_DATASET_PATH = PROCESSED_DATA_DIR / "myntra_bugs_300_cleaned.csv"

load_dotenv(PROJECT_ROOT / ".env")

VALID_LLM_PROVIDERS = {"groq", "gemini"}
DEFAULT_LLM_PROVIDER = "groq"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_GEMINI_MODEL = "gemini-3.1-flash-lite"


@dataclass(frozen=True)
class JiraConfig:
    """Connection settings and optional custom field IDs for Jira Cloud REST API."""

    base_url: str
    email: str
    api_token: str
    project_key: str
    issue_type: str = "Bug"
    custom_fields: dict[str, str] = field(default_factory=dict)

    @property
    def is_configured(self) -> bool:
        """Return True when all required Jira connection fields appear populated."""
        placeholders = {
            "",
            "https://your-domain.atlassian.net",
            "your-email@example.com",
            "your_jira_api_token_here",
        }
        return (
            self.base_url not in placeholders
            and self.email not in placeholders
            and self.api_token not in placeholders
            and bool(self.project_key)
        )


def get_jira_config() -> JiraConfig:
    """Read Jira configuration and optional custom field mappings from environment."""
    cf_env_map = {
        "root_cause": "JIRA_CF_ROOT_CAUSE",
        "resolution_details": "JIRA_CF_RESOLUTION_DETAILS",
        "module": "JIRA_CF_MODULE",
        "environment": "JIRA_CF_ENVIRONMENT",
        "external_id": "JIRA_CF_EXTERNAL_ID",
        "affected_area": "JIRA_CF_AFFECTED_AREA",
        "customer_impact": "JIRA_CF_CUSTOMER_IMPACT",
        "frequency": "JIRA_CF_FREQUENCY",
        "reproducibility": "JIRA_CF_REPRODUCIBILITY",
        "steps_to_reproduce": "JIRA_CF_STEPS_TO_REPRODUCE",
        "expected_result": "JIRA_CF_EXPECTED_RESULT",
        "actual_result": "JIRA_CF_ACTUAL_RESULT",
        "workaround": "JIRA_CF_WORKAROUND",
        "rca_status": "JIRA_CF_RCA_STATUS",
        "logs_evidence": "JIRA_CF_LOGS_EVIDENCE",
        "business_impact": "JIRA_CF_BUSINESS_IMPACT",
        "test_data_preconditions": "JIRA_CF_TEST_DATA_PRECONDITIONS",
    }
    custom_fields = {
        logical: os.getenv(env_key, "").strip()
        for logical, env_key in cf_env_map.items()
        if os.getenv(env_key, "").strip()
    }
    return JiraConfig(
        base_url=os.getenv("JIRA_BASE_URL", "").strip().rstrip("/"),
        email=os.getenv("JIRA_EMAIL", "").strip(),
        api_token=os.getenv("JIRA_API_TOKEN", "").strip(),
        project_key=os.getenv("JIRA_PROJECT_KEY", "MYNTRASYN").strip() or "MYNTRASYN",
        issue_type=os.getenv("JIRA_ISSUE_TYPE", "Bug").strip() or "Bug",
        custom_fields=custom_fields,
    )


def get_dataset_path(override_path: str | Path | None = None) -> Path:
    """Resolve the path to the bug CSV dataset."""
    if override_path:
        p = Path(override_path)
        return p if p.is_absolute() else (PROJECT_ROOT / p)
    raw = os.getenv("BUG_DATASET_PATH", "").strip()
    if raw:
        p = Path(raw)
        return p if p.is_absolute() else (PROJECT_ROOT / p)
    return DEFAULT_DATASET_PATH


def get_llm_provider(override_provider: str | None = None) -> str:
    """Retrieve the configured LLM provider ('groq' or 'gemini')."""
    raw = (override_provider or os.getenv("LLM_PROVIDER", "")).strip().lower()
    if raw in VALID_LLM_PROVIDERS:
        return raw
    return DEFAULT_LLM_PROVIDER


def _read_api_key(env_vars: tuple[str, ...], placeholders: tuple[str, ...], override_key: str | None = None) -> str | None:
    if override_key and override_key.strip():
        return override_key.strip()
    for var in env_vars:
        key = os.getenv(var, "").strip()
        if key and key not in placeholders:
            return key
    return None


def get_groq_api_key(override_key: str | None = None) -> str | None:
    """Retrieve the Groq API key from arguments or environment."""
    return _read_api_key(
        ("GROQ_API_KEY",),
        ("your_groq_api_key_here", "gsk_your_groq_api_key_here"),
        override_key,
    )


def get_groq_model(override_model: str | None = None) -> str:
    """Retrieve the configured Groq model name or default."""
    if override_model and override_model.strip():
        return override_model.strip()
    return os.getenv("GROQ_MODEL", "").strip() or DEFAULT_GROQ_MODEL


def get_gemini_api_key(override_key: str | None = None) -> str | None:
    """Retrieve the Gemini API key from arguments or environment."""
    return _read_api_key(
        ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        ("your_gemini_api_key_here",),
        override_key,
    )


def get_gemini_model(override_model: str | None = None) -> str:
    """Retrieve the configured Gemini model name or default."""
    if override_model and override_model.strip():
        return override_model.strip()
    return os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL
