"""Groq judge LLM wrapper for DeepEval with rate-limit backoff and token accounting."""
from __future__ import annotations

import asyncio
import contextvars
import json
import os
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

from dotenv import load_dotenv
from deepeval.models import DeepEvalBaseLLM
from groq import Groq, RateLimitError
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_JUDGE_MODEL = "openai/gpt-oss-120b"


@dataclass
class TokenStats:
    """Tracks token usage and call counts for a single evaluation run."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    calls: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def add(self, prompt: int, completion: int) -> None:
        self.prompt_tokens += int(prompt or 0)
        self.completion_tokens += int(completion or 0)
        self.calls += 1


_JUDGE_LOCK = threading.Lock()
_ACTIVE_TRACKER: contextvars.ContextVar[TokenStats | None] = contextvars.ContextVar(
    "judge_token_tracker", default=None
)


@contextmanager
def track_judge_tokens() -> Iterator[TokenStats]:
    """Collect judge token usage across sync and async/to_thread calls."""
    stats = TokenStats()
    token = _ACTIVE_TRACKER.set(stats)
    try:
        yield stats
    finally:
        _ACTIVE_TRACKER.reset(token)


def _is_rate_limit_error(exc: BaseException) -> bool:
    """Detect Groq 429s even when wrapped by DeepEval's tenacity RetryError."""
    if isinstance(exc, RateLimitError):
        return True
    name = type(exc).__name__.lower()
    msg = str(exc).lower()
    if "retryerror" in name or "ratelimit" in name:
        return True
    if "429" in msg or "rate limit" in msg or "rate_limit" in msg:
        return True
    cause = getattr(exc, "__cause__", None) or getattr(exc, "__context__", None)
    if cause and cause is not exc:
        return _is_rate_limit_error(cause)
    return False


def get_groq_api_key() -> str | None:
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key or key in {"gsk_your_groq_api_key_here", "your_groq_api_key_here"}:
        return None
    return key


def get_judge_model_name() -> str:
    return (
        os.getenv("JUDGE_MODEL", "").strip()
        or os.getenv("GROQ_MODEL", "").strip()
        or DEFAULT_JUDGE_MODEL
    )


class GroqJudge(DeepEvalBaseLLM):
    """DeepEval judge backed by Groq with serialized calls and 60s rate-limit backoff."""

    def __init__(
        self,
        model_name: str | None = None,
        api_key: str | None = None,
        max_retries: int = 4,
        backoff_seconds: float = 62.0,
    ) -> None:
        self.model_name = model_name or get_judge_model_name()
        self.api_key = api_key or get_groq_api_key()
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self._client: Groq | None = None
        super().__init__(model_name=self.model_name)

    def load_model(self) -> Groq:
        if self._client is None:
            if not self.api_key:
                raise RuntimeError("GROQ_API_KEY is not configured in DeepevalDashboard/.env")
            self._client = Groq(api_key=self.api_key)
        return self._client

    def get_model_name(self) -> str:
        return self.model_name

    def _call_groq(self, prompt: str, schema: type[BaseModel] | None = None) -> Any:
        client = self.load_model()
        kwargs: dict[str, Any] = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
            "max_tokens": 1024,
        }
        if schema is not None:
            kwargs["response_format"] = {"type": "json_object"}

        for attempt in range(self.max_retries + 1):
            with _JUDGE_LOCK:
                try:
                    resp = client.chat.completions.create(**kwargs)
                    usage = getattr(resp, "usage", None)
                    tracker = _ACTIVE_TRACKER.get()
                    if tracker is not None:
                        tracker.add(
                            getattr(usage, "prompt_tokens", 0) if usage else 0,
                            getattr(usage, "completion_tokens", 0) if usage else 0,
                        )
                    content = (resp.choices[0].message.content or "").strip()
                    if schema is not None:
                        try:
                            return schema.model_validate_json(content)
                        except Exception:
                            data = json.loads(content)
                            return schema.model_validate(data)
                    return content
                except Exception as exc:
                    if _is_rate_limit_error(exc) and attempt < self.max_retries:
                        time.sleep(self.backoff_seconds)
                        continue
                    raise

    def generate(self, prompt: str, schema: type[BaseModel] | None = None) -> Any:
        return self._call_groq(prompt, schema=schema)

    async def a_generate(self, prompt: str, schema: type[BaseModel] | None = None) -> Any:
        return await asyncio.to_thread(self._call_groq, prompt, schema)


def build_judge() -> GroqJudge:
    """Create the configured GroqJudge instance."""
    return GroqJudge()
