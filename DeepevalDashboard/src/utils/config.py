"""Configuration and environment management for DeepevalDashboard."""
import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"

# Load project-local .env file at startup if present
load_dotenv(PROJECT_ROOT / ".env")

VALID_LLM_PROVIDERS = {"openai", "gemini", "groq"}
DEFAULT_LLM_PROVIDER = "openai"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_GEMINI_MODEL = "gemini-3.1-flash-lite"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"


def get_llm_provider(override_provider: str | None = None) -> str:
    """Retrieve the configured LLM judge provider ('openai', 'gemini', or 'groq')."""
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


def get_openai_api_key(override_key: str | None = None) -> str | None:
    """Retrieve the OpenAI API key from arguments or environment."""
    return _read_api_key(
        ("OPENAI_API_KEY",),
        ("your_openai_api_key_here", "sk-proj-your_openai_api_key_here"),
        override_key,
    )


def get_openai_model(override_model: str | None = None) -> str:
    """Retrieve the configured OpenAI model name or default."""
    if override_model and override_model.strip():
        return override_model.strip()
    return os.getenv("OPENAI_MODEL", "").strip() or DEFAULT_OPENAI_MODEL


def get_gemini_api_key(override_key: str | None = None) -> str | None:
    """Retrieve the Gemini API key from arguments or environment."""
    return _read_api_key(("GEMINI_API_KEY", "GOOGLE_API_KEY"), ("your_gemini_api_key_here",), override_key)


def get_gemini_model(override_model: str | None = None) -> str:
    """Retrieve the configured Gemini model name or default."""
    if override_model and override_model.strip():
        return override_model.strip()
    return os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL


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


def get_confident_api_key(override_key: str | None = None) -> str | None:
    """Retrieve the optional Confident AI / DeepEval Cloud API key."""
    return _read_api_key(
        ("CONFIDENT_API_KEY",),
        ("your_confident_api_key_here", "confident_us_your_confident_ai_key_here"),
        override_key,
    )
