"""Unit tests for triage_agent JSON extraction, validation, and provider routing."""
import json
from unittest.mock import patch

import pytest

from src.agent.triage_agent import (
    TriageAgentError,
    extract_json_object,
    format_triage_markdown,
    triage_and_generate_test_cases,
)


def _sample_llm_json() -> str:
    payload = {
        "verified_facts": ["Ticket UI-1 reports Primary Navigation Bar shifted right on Dashboard."],
        "missing_information": ["fixed_version: Insufficient information to determine."],
        "ticket_summary": {
            "concise_summary": "Primary Navigation Bar shifts right on Dashboard in Firefox on macOS Sonoma.",
            "classification": "UI layout and alignment",
            "affected_module": "Dashboard",
            "environment_snapshot": "QA | Firefox | macOS Sonoma | 1366x768 | Web 3.8",
        },
        "triage_report": {
            "reproducibility_assessment": "Clear 5-step reproduction provided.",
            "user_impact": "Prevents or confuses normal interaction with primary navigation bar.",
            "triage_decision": "Ready for Engineering",
            "triage_rationale": "Environment, steps, expected, and actual results are all present.",
            "regression_risk": "Yes — navigation component affects primary Dashboard flow.",
        },
        "recommended_severity": {
            "value": "High",
            "matches_ticket_severity": True,
            "justification": "Matches ticket severity High; blocks normal navigation usage.",
        },
        "recommended_priority": {
            "value": "P2",
            "matches_ticket_priority": True,
            "justification": "Matches ticket reported priority P2.",
        },
        "root_cause_hypotheses": [
            {
                "hypothesis": "Container width or layout calculation may conflict when left navigation expands — Inference (low confidence)",
                "confidence": "Inference (low confidence)",
                "supporting_facts": ["Occurs after user expands the left navigation at 1366x768."],
                "verification_steps": ["Inspect computed layout styles on the Dashboard header in Firefox DevTools."],
            }
        ],
        "test_cases": [
            {
                "id": "TC-01",
                "category": "Positive",
                "title": "Verify primary navigation bar alignment when expanding left navigation",
                "preconditions": "User on Dashboard in Firefox on macOS Sonoma at 1366x768.",
                "steps": ["Open Dashboard", "Expand left navigation", "Verify alignment"],
                "expected_result": "Primary navigation bar stays aligned and usable.",
            },
            {
                "id": "TC-02",
                "category": "Negative",
                "title": "Verify repeated expand/collapse interaction on left navigation",
                "preconditions": "User on Dashboard.",
                "steps": ["Rapidly toggle left navigation"],
                "expected_result": "No persistent horizontal shift occurs.",
            },
            {
                "id": "TC-03",
                "category": "Boundary",
                "title": "Verify layout at 1366x768 viewport boundary",
                "preconditions": "Viewport set to 1366x768.",
                "steps": ["Expand left navigation"],
                "expected_result": "Navigation bar remains within viewport bounds.",
            },
            {
                "id": "TC-04",
                "category": "Exploratory",
                "title": "Explore adjacent Dashboard header controls after expanding navigation",
                "preconditions": "User on Dashboard.",
                "steps": ["Expand left navigation", "Interact with adjacent navigation items"],
                "expected_result": "All navigation items remain clickable.",
            },
            {
                "id": "TC-05",
                "category": "Regression",
                "title": "Verify Dashboard primary navigation in alternate supported browser",
                "preconditions": "Dashboard loaded.",
                "steps": ["Expand left navigation"],
                "expected_result": "No layout shift occurs.",
            },
        ],
        "self_validation_check": {
            "passed": True,
            "notes": ["All assertions traced to ticket UI-1; root cause marked as Inference (low confidence)."],
        },
    }
    return json.dumps(payload)


def test_extract_json_object_handles_fenced_json():
    raw = "Here is the output:\n```json\n{\"a\": 1, \"b\": \"ok\"}\n```"
    assert extract_json_object(raw) == {"a": 1, "b": "ok"}


def test_extract_json_object_raises_on_empty():
    with pytest.raises(TriageAgentError):
        extract_json_object("   ")


def test_triage_agent_groq_flow(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    ticket = {"key": "UI-1", "summary": "[UI-001] Primary Navigation Bar shifted"}

    with patch("src.agent.triage_agent._call_groq", return_value=_sample_llm_json()) as mock_groq:
        result = triage_and_generate_test_cases(ticket, provider="groq", model_name="openai/gpt-oss-120b")

    mock_groq.assert_called_once()
    assert result.provider_used == "groq"
    assert result.model_used == "openai/gpt-oss-120b"
    assert len(result.test_cases) == 5
    assert result.self_validation_check.passed is True

    md = format_triage_markdown(ticket, result)
    assert "# AI Bug Triage & Test Cases — UI-1" in md
    assert "TC-05 [Regression]" in md


def test_triage_agent_gemini_flow(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    ticket = {"key": "UI-1", "summary": "[UI-001] Primary Navigation Bar shifted"}

    with patch("src.agent.triage_agent._call_gemini", return_value=_sample_llm_json()) as mock_gem:
        result = triage_and_generate_test_cases(ticket, provider="gemini")

    mock_gem.assert_called_once()
    assert result.provider_used == "gemini"
    assert result.recommended_severity.value == "High"


def test_triage_agent_missing_key_raises(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "your_groq_api_key_here")
    with pytest.raises(TriageAgentError):
        triage_and_generate_test_cases({"key": "UI-1"}, provider="groq")
