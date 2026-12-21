"""Shared pytest fixtures for DeepEval chatbot and RAG suites."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from llm_providers.judge import GroqJudge, build_judge, get_groq_api_key
from targets.chatbot import ChatbotTarget
from targets.rag import RagTarget


@pytest.fixture(scope="session")
def chatbot_target() -> ChatbotTarget:
    target = ChatbotTarget()
    if not target.is_live():
        pytest.skip(f"Chatbot target at {target.base_url} is offline or in mock mode.")
    return target


@pytest.fixture(scope="session")
def rag_target() -> RagTarget:
    target = RagTarget()
    if not target.is_live():
        pytest.skip(f"RAG Explorer target at {target.base_url} is offline or in mock mode.")
    if target.chunk_count() == 0:
        pytest.skip("RAG Explorer vector store is empty (seed via /ingest first).")
    return target


@pytest.fixture(scope="session")
def judge() -> GroqJudge:
    if not get_groq_api_key():
        pytest.skip("GROQ_API_KEY is not configured in DeepevalDashboard/.env.")
    return build_judge()
