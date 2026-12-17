"""Configuration and environment management for Bugtriage_and_testcasegenarator."""
import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "Data"
DEFAULT_DATASET_PATH = DATA_DIR / "jira_ui_bugs_200.csv"

# Load project-local .env file at startup if present
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_LLM_PROVIDER = "groq"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_GEMINI_MODEL = "gemini-3.1-flash-lite"
DEFAULT_TEMPERATURE = 0.0


@dataclass(frozen=True)
class JiraConfig:
    """Connection settings for Jira Cloud REST API."""

    base_url: str
    email: str
    api_token: str
    project_key: str

    @property
    def is_configured(self) -> bool:
        """Return True when all required Jira fields appear populated."""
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
    """Read Jira configuration from environment variables."""
    return JiraConfig(
        base_url=os.getenv("JIRA_BASE_URL", "").strip().rstrip("/"),
        email=os.getenv("JIRA_EMAIL", "").strip(),
        api_token=os.getenv("JIRA_API_TOKEN", "").strip(),
        project_key=os.getenv("JIRA_PROJECT_KEY", "UI").strip(),
    )


def get_llm_provider(override_provider: str | None = None) -> str:
    """Retrieve the configured LLM provider ('groq' or 'gemini')."""
    raw = (override_provider or os.getenv("LLM_PROVIDER", "")).strip().lower()
    if raw in {"groq", "gemini"}:
        return raw
    return DEFAULT_LLM_PROVIDER


def get_groq_api_key(override_key: str | None = None) -> str | None:
    """Retrieve the Groq API key from arguments or environment."""
    if override_key and override_key.strip():
        return override_key.strip()
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key or key == "your_groq_api_key_here":
        return None
    return key


def get_groq_model(override_model: str | None = None) -> str:
    """Retrieve the configured Groq model name or default."""
    if override_model and override_model.strip():
        return override_model.strip()
    return os.getenv("GROQ_MODEL", "").strip() or DEFAULT_GROQ_MODEL


def get_gemini_api_key(override_key: str | None = None) -> str | None:
    """Retrieve the Gemini API key from arguments or environment."""
    if override_key and override_key.strip():
        return override_key.strip()
    key = os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("GOOGLE_API_KEY", "").strip()
    if not key or key == "your_gemini_api_key_here":
        return None
    return key


def get_gemini_model(override_model: str | None = None) -> str:
    """Retrieve the configured Gemini model name or default."""
    if override_model and override_model.strip():
        return override_model.strip()
    return os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL
