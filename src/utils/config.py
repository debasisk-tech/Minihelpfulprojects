"""Configuration and environment management for MiniHelloagent."""
import os
from dotenv import load_dotenv

# Load .env file at startup
load_dotenv()


def get_openai_api_key(override_key: str | None = None) -> str | None:
    """Retrieve the OpenAI API key from arguments or environment."""
    if override_key and override_key.strip():
        return override_key.strip()
    return os.getenv("OPENAI_API_KEY", "").strip() or None


def get_gemini_api_key(override_key: str | None = None) -> str | None:
    """Retrieve the Gemini API key from arguments or environment."""
    if override_key and override_key.strip():
        return override_key.strip()
    return os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("GOOGLE_API_KEY", "").strip() or None


DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_GEMINI_MODEL = "gemini-3.1-flash-lite"
DEFAULT_TEMPERATURE = 0.0
FALLBACK_NOT_FOUND_MESSAGE = "I could not find this information in the uploaded files."
