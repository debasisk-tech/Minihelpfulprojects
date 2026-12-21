"""Smoke & sanity tests verifying both apps, vector store, and judge wiring."""
from __future__ import annotations

import pytest

from llm_providers.judge import build_judge, get_groq_api_key
from targets.chatbot import ChatbotTarget
from targets.rag import RagTarget

pytestmark = pytest.mark.smoke


def test_chatbot_is_up_and_live():
    chatbot = ChatbotTarget()
    health = chatbot.health()
    assert health.get("status") == "ok"
    assert health.get("groq_configured") is True, "Chatbot is in mock mode; set GROQ_API_KEY."


def test_rag_is_up_live_and_seeded():
    rag = RagTarget()
    health = rag.health()
    assert health.get("status") == "ok"
    assert health.get("groq_configured") is True, "RAG Explorer is in mock mode; set GROQ_API_KEY."
    chunks = (health.get("stats") or {}).get("chunks", 0)
    assert chunks > 0, "RAG vector store has 0 chunks; seed via http://127.0.0.1:8202/ingest."


def test_judge_is_configured_and_responds():
    if not get_groq_api_key():
        pytest.skip("GROQ_API_KEY is not configured in DeepevalDashboard/.env.")
    judge = build_judge()
    reply = judge.generate("Reply with the single word OK.")
    assert "ok" in reply.lower()
