"""Configuration settings for playwright-test-studio-agent."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env", override=False)

BASE_URL: str = os.getenv(
    "TTACART_BASE_URL",
    "https://app.thetestingacademy.com/playwright/ttacart/",
).rstrip("/") + "/"

DEMO_PASSWORD: str = os.getenv("TTACART_PASSWORD", "tta_secret")
DEFAULT_TIMEOUT_MS: int = int(os.getenv("DEFAULT_TIMEOUT_MS", "10000"))
SLOW_MO_MS: int = int(os.getenv("SLOW_MO_MS", "250"))
REPORTS_DIR: Path = PROJECT_ROOT / "reports"
SCREENSHOTS_DIR: Path = REPORTS_DIR / "screenshots"


def get_groq_api_key() -> str:
    """Return configured GROQ_API_KEY or empty string if unset/placeholder."""
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key or key.lower().startswith("your_"):
        return ""
    return key


def get_groq_model() -> str:
    """Return configured Groq model name."""
    return os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"
