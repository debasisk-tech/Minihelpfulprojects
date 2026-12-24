"""Central configuration for multisource-playwright-agent."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env", override=False)

BASE_URL: str = os.getenv(
    "TTACART_BASE_URL",
    "https://app.thetestingacademy.com/playwright/ttacart/",
).rstrip("/") + "/"
DEMO_PASSWORD: str = os.getenv("TTACART_PASSWORD", "tta_secret")
PLAYWRIGHT_CHANNEL: str = os.getenv("PLAYWRIGHT_CHANNEL", "").strip()

REPORTS_DIR: Path = PROJECT_ROOT / "reports"
SCREENSHOTS_DIR: Path = REPORTS_DIR / "screenshots"
HISTORY_DB_PATH: Path = REPORTS_DIR / "history.db"


def get_groq_api_key() -> str:
    key = os.getenv("GROQ_API_KEY", "").strip()
    return "" if not key or key.lower().startswith("your_") else key


def get_groq_model() -> str:
    return os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"


def get_whisper_model() -> str:
    return os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3-turbo").strip() or "whisper-large-v3-turbo"


@dataclass(frozen=True)
class JiraConfig:
    base_url: str
    email: str
    api_token: str
    project_key: str

    @property
    def is_configured(self) -> bool:
        return bool(
            self.base_url
            and self.email
            and self.api_token
            and self.project_key
            and "your-" not in self.base_url
            and "your_" not in self.api_token
        )


def get_jira_config() -> JiraConfig:
    return JiraConfig(
        base_url=os.getenv("JIRA_BASE_URL", "").strip().rstrip("/"),
        email=os.getenv("JIRA_EMAIL", "").strip(),
        api_token=os.getenv("JIRA_API_TOKEN", "").strip(),
        project_key=os.getenv("JIRA_PROJECT_KEY", "TTADEMO").strip(),
    )


@dataclass(frozen=True)
class SmtpConfig:
    host: str
    port: int
    user: str
    password: str
    sender: str

    @property
    def is_configured(self) -> bool:
        return bool(self.host and self.port and self.user and self.password and "your_" not in self.password)


def get_smtp_config() -> SmtpConfig:
    user = os.getenv("SMTP_USER", "").strip()
    return SmtpConfig(
        host=os.getenv("SMTP_HOST", "sandbox.smtp.mailtrap.io").strip(),
        port=int(os.getenv("SMTP_PORT", "2525")),
        user=user,
        password=os.getenv("SMTP_PASS", "").strip(),
        sender=os.getenv("SMTP_SENDER", "").strip() or "qa-studio@multisource-playwright.local",
    )
