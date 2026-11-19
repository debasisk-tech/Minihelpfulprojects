"""Unit tests for Hello Agent prompt and agent initialization."""
import pandas as pd
import pytest

from src.agent.prompts import STRICT_DATA_SYSTEM_PROMPT, SUGGESTED_QUESTIONS
from src.agent.faq_agent import create_faq_agent, ask_faq_agent


def test_prompts_contain_strict_rules():
    assert "Do NOT answer from general world knowledge" in STRICT_DATA_SYSTEM_PROMPT
    assert "I could not find this information in the uploaded files" in STRICT_DATA_SYSTEM_PROMPT
    assert len(SUGGESTED_QUESTIONS) >= 4


def test_create_agent_requires_dataframe():
    with pytest.raises(ValueError, match="At least one DataFrame"):
        create_faq_agent([], api_key="dummy_key")


def test_create_agent_requires_api_key():
    df = pd.DataFrame({"col": [1, 2]})
    with pytest.raises(ValueError, match="API key is required"):
        create_faq_agent([df], api_key="")


def test_ask_empty_question():
    resp = ask_faq_agent(None, "   ")
    assert resp == "Please provide a question."
