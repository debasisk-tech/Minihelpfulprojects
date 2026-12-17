"""Prompt builders grounded in Anti-HallucinationRule.md."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.utils.config import PROJECT_ROOT

ANTI_HALLUCINATION_RULES_PATH = PROJECT_ROOT / "Anti-HallucinationRule.md"

_FALLBACK_RULES = (
    "You are a Senior QA Engineer operating under strict anti-hallucination rules. "
    "Only use facts explicitly present in the Jira ticket. Never invent UI controls, "
    "APIs, file paths, or error codes. Mark missing details as "
    "'Insufficient information to determine.' and label any root-cause inference as "
    "'Inference (low confidence)'."
)

OUTPUT_JSON_SCHEMA_INSTRUCTIONS = """Return ONLY a single valid JSON object (no markdown fences, no prose outside JSON) matching this exact structure:
{
  "verified_facts": [
    "Direct factual bullet traceable to the Jira ticket"
  ],
  "missing_information": [
    "Field or detail that is missing, N/A, or unclear — Insufficient information to determine."
  ],
  "ticket_summary": {
    "concise_summary": "1-2 sentence factual summary of the bug from the ticket",
    "classification": "Bug category / UI area from the ticket",
    "affected_module": "Module named in the ticket or 'Insufficient information to determine.'",
    "environment_snapshot": "Browser, OS, resolution, environment, affected_version from ticket"
  },
  "triage_report": {
    "reproducibility_assessment": "Assessment based strictly on provided preconditions and steps",
    "user_impact": "Impact described in actual_result / description",
    "triage_decision": "Ready for Engineering | Needs Info | Ready for QA Verification",
    "triage_rationale": "Why this decision follows from verified facts",
    "regression_risk": "Yes/No and brief explanation grounded in ticket fields"
  },
  "recommended_severity": {
    "value": "Critical | High | Medium | Low",
    "matches_ticket_severity": true,
    "justification": "Grounded explanation referencing verified ticket impact"
  },
  "recommended_priority": {
    "value": "Highest | High | Medium | Low | Lowest | P1 | P2 | P3",
    "matches_ticket_priority": true,
    "justification": "Grounded explanation referencing verified ticket priority and impact"
  },
  "root_cause_hypotheses": [
    {
      "hypothesis": "Diagnostic hypothesis grounded in symptoms — Inference (low confidence)",
      "confidence": "Inference (low confidence)",
      "supporting_facts": ["Verified fact from ticket supporting this hypothesis"],
      "verification_steps": ["Concrete DevTools/browser/UI inspection step without inventing code paths"]
    }
  ],
  "test_cases": [
    {
      "id": "TC-01",
      "category": "Positive | Negative | Boundary | Exploratory | Regression",
      "title": "Short descriptive title referencing only ticket components/flows",
      "preconditions": "Preconditions grounded in the ticket",
      "steps": ["Action step without numbering prefix", "Next action step"],
      "expected_result": "Expected UI behavior grounded in the ticket"
    }
  ],
  "self_validation_check": {
    "passed": true,
    "notes": [
      "Audit statement confirming zero invented UI/API/code details and proper inference/missing labels"
    ]
  }
}

Include at least 1 test case in each of the 5 categories: Positive, Negative, Boundary, Exploratory, and Regression.
Do NOT invent specific unstated pixel widths, thresholds, or controls in Boundary/Negative test cases — base boundaries on values explicitly stated in the ticket (e.g. 1366x768) or describe relative variations clearly without fabricating specs."""


def load_anti_hallucination_rules(rules_path: Path = ANTI_HALLUCINATION_RULES_PATH) -> str:
    """Load the project's Anti-HallucinationRule.md as the single source of truth."""
    if rules_path.exists():
        return rules_path.read_text(encoding="utf-8").strip()
    return _FALLBACK_RULES


def build_system_prompt(rules_path: Path = ANTI_HALLUCINATION_RULES_PATH) -> str:
    """Combine the project's anti-hallucination specification with the output JSON schema."""
    rules = load_anti_hallucination_rules(rules_path=rules_path)
    return f"{rules}\n\n## STRICT JSON OUTPUT SCHEMA\n{OUTPUT_JSON_SCHEMA_INSTRUCTIONS}"


def build_ticket_user_prompt(ticket: dict[str, Any], extra_context: str = "") -> str:
    """Serialize sanitized Jira ticket fields into a deterministic user prompt."""
    safe_ticket = {
        "jira_key": ticket.get("key") or "Insufficient information to determine.",
        "original_bug_id": ticket.get("original_bug_id") or "Insufficient information to determine.",
        "summary": ticket.get("summary") or "Insufficient information to determine.",
        "issue_type": ticket.get("issue_type") or "Insufficient information to determine.",
        "jira_status": ticket.get("status") or "Insufficient information to determine.",
        "jira_priority": ticket.get("priority") or "Insufficient information to determine.",
        "labels": ticket.get("labels") or [],
        "module": ticket.get("module") or "Insufficient information to determine.",
        "bug_category": ticket.get("bug_category") or "Insufficient information to determine.",
        "severity": ticket.get("severity") or "Insufficient information to determine.",
        "reported_priority": ticket.get("reported_priority") or "Insufficient information to determine.",
        "reported_status": ticket.get("reported_status") or "Insufficient information to determine.",
        "environment": ticket.get("environment") or "Insufficient information to determine.",
        "browser": ticket.get("browser") or "Insufficient information to determine.",
        "operating_system": ticket.get("operating_system") or "Insufficient information to determine.",
        "screen_resolution": ticket.get("screen_resolution") or "Insufficient information to determine.",
        "affected_version": ticket.get("affected_version") or "Insufficient information to determine.",
        "fixed_version": ticket.get("fixed_version") or "Insufficient information to determine.",
        "regression_required": ticket.get("regression_required") or "Insufficient information to determine.",
        "description": ticket.get("description") or "Insufficient information to determine.",
        "preconditions": ticket.get("preconditions") or "Insufficient information to determine.",
        "steps_to_reproduce": ticket.get("steps_to_reproduce") or "Insufficient information to determine.",
        "expected_result": ticket.get("expected_result") or "Insufficient information to determine.",
        "actual_result": ticket.get("actual_result") or "Insufficient information to determine.",
        "comments": ticket.get("comments") or [],
    }

    ticket_json = json.dumps(safe_ticket, indent=2, ensure_ascii=False)
    extra_block = (
        f"\n\nUSER ADDITIONAL CONTEXT:\n{extra_context.strip()}"
        if extra_context and extra_context.strip()
        else ""
    )

    return (
        "Analyze the following Jira UI bug ticket strictly following the Anti-Hallucination Rules "
        "and return ONLY the JSON object specified in the schema.\n\n"
        f"JIRA TICKET DATA:\n{ticket_json}{extra_block}"
    )
