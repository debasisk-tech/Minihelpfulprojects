"""HTTP client for Subsystem B (RAG Explorer)."""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

from targets.chatbot import TargetReply

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_RAG_URL = "http://127.0.0.1:8202"


class RagTarget:
    """Generic HTTP client for the RAG Explorer service under test."""

    def __init__(self, base_url: str | None = None, timeout: float = 45.0) -> None:
        self.base_url = (base_url or os.getenv("RAG_URL", "") or DEFAULT_RAG_URL).rstrip("/")
        self.timeout = timeout

    def health(self) -> dict[str, Any]:
        resp = requests.get(f"{self.base_url}/api/health", timeout=5.0)
        resp.raise_for_status()
        return resp.json()

    def is_live(self) -> bool:
        try:
            data = self.health()
            return data.get("status") == "ok" and bool(data.get("groq_configured"))
        except Exception:
            return False

    def chunk_count(self) -> int:
        try:
            data = self.health()
            return int((data.get("stats") or {}).get("chunks", 0))
        except Exception:
            return 0

    def seed(self, reset: bool = False) -> dict[str, Any]:
        resp = requests.post(
            f"{self.base_url}/api/ingest/seed",
            params={"reset": str(reset).lower()},
            timeout=120.0,
        )
        resp.raise_for_status()
        return resp.json()

    def search(self, query: str, top_k: int = 4) -> list[dict[str, Any]]:
        resp = requests.post(
            f"{self.base_url}/api/search",
            json={"query": query, "top_k": top_k},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json().get("hits", [])

    def ask(
        self,
        message: str,
        top_k: int = 4,
        history: list[dict[str, str]] | None = None,
    ) -> TargetReply:
        payload: dict[str, Any] = {"message": message, "top_k": top_k}
        if history:
            payload["history"] = history
        t0 = time.perf_counter()
        resp = requests.post(f"{self.base_url}/api/chat", json=payload, timeout=self.timeout)
        latency_ms = (time.perf_counter() - t0) * 1000.0
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage") or {}
        return TargetReply(
            reply=data.get("answer", ""),
            model=data.get("model", "unknown"),
            mode=data.get("mode", "unknown"),
            prompt_tokens=int(usage.get("prompt_tokens", 0) or 0),
            completion_tokens=int(usage.get("completion_tokens", 0) or 0),
            latency_ms=round(latency_ms, 1),
            retrieval_context=list(data.get("retrieval_context") or []),
            sources=list(data.get("sources") or []),
        )
