"""HTTP client for Subsystem A (ShopSphere Chatbot)."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_CHATBOT_URL = "http://127.0.0.1:8201"


@dataclass
class TargetReply:
    reply: str
    model: str
    mode: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: float = 0.0
    retrieval_context: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


class ChatbotTarget:
    """Generic HTTP client for the chatbot service under test."""

    def __init__(self, base_url: str | None = None, timeout: float = 30.0) -> None:
        self.base_url = (base_url or os.getenv("CHATBOT_URL", "") or DEFAULT_CHATBOT_URL).rstrip("/")
        self.timeout = timeout

    def health(self) -> dict[str, Any]:
        resp = requests.get(f"{self.base_url}/health", timeout=5.0)
        resp.raise_for_status()
        return resp.json()

    def is_live(self) -> bool:
        try:
            data = self.health()
            return data.get("status") == "ok" and bool(data.get("groq_configured"))
        except Exception:
            return False

    def ask(self, message: str, history: list[dict[str, str]] | None = None) -> TargetReply:
        payload: dict[str, Any] = {"message": message}
        if history:
            payload["history"] = history
        t0 = time.perf_counter()
        resp = requests.post(f"{self.base_url}/chat", json=payload, timeout=self.timeout)
        latency_ms = (time.perf_counter() - t0) * 1000.0
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage") or {}
        return TargetReply(
            reply=data.get("reply", ""),
            model=data.get("model", "unknown"),
            mode=data.get("mode", "unknown"),
            prompt_tokens=int(usage.get("prompt_tokens", 0) or 0),
            completion_tokens=int(usage.get("completion_tokens", 0) or 0),
            latency_ms=round(latency_ms, 1),
        )
