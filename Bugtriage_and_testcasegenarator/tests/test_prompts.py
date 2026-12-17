"""Unit tests for grounded prompt builders."""
import json

from src.agent.prompts import (
    build_system_prompt,
    build_ticket_user_prompt,
    load_anti_hallucination_rules,
)


def test_load_anti_hallucination_rules_reads_markdown_file():
    rules = load_anti_hallucination_rules()
    assert "Anti-Hallucination Rules" in rules
    assert "Insufficient information to determine." in rules
    assert "Inference (low confidence)" in rules


def test_build_system_prompt_includes_rules_and_schema():
    prompt = build_system_prompt()
    assert "STRICT JSON OUTPUT SCHEMA" in prompt
    assert "verified_facts" in prompt
    assert "missing_information" in prompt
    assert "self_validation_check" in prompt


def test_build_ticket_user_prompt_handles_missing_fields_and_extra_context():
    ticket = {
        "key": "UI-1",
        "summary": "[UI-001] Primary Navigation Bar shifted",
        "severity": "High",
        "fixed_version": "",
    }
    user_prompt = build_ticket_user_prompt(ticket, extra_context="Reproduced on staging.")
    assert "UI-1" in user_prompt
    assert "Insufficient information to determine." in user_prompt
    assert "USER ADDITIONAL CONTEXT:\nReproduced on staging." in user_prompt

    # Ensure embedded ticket payload is valid JSON
    json_block = user_prompt.split("JIRA TICKET DATA:\n", 1)[1].split("\n\nUSER ADDITIONAL CONTEXT:", 1)[0]
    parsed = json.loads(json_block)
    assert parsed["fixed_version"] == "Insufficient information to determine."
