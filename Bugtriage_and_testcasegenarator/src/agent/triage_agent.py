"""AI bug triage and test case generation agent supporting Groq and Google Gemini."""
from __future__ import annotations

import json
import re
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from src.agent.prompts import build_system_prompt, build_ticket_user_prompt
from src.utils.config import (
    DEFAULT_TEMPERATURE,
    get_gemini_api_key,
    get_gemini_model,
    get_groq_api_key,
    get_groq_model,
    get_llm_provider,
)


class TriageAgentError(RuntimeError):
    """Raised when LLM triage configuration, invocation, or parsing fails."""


class TicketSummaryOutput(BaseModel):
    concise_summary: str = "Insufficient information to determine."
    classification: str = "Insufficient information to determine."
    affected_module: str = "Insufficient information to determine."
    environment_snapshot: str = "Insufficient information to determine."


class TriageReportOutput(BaseModel):
    reproducibility_assessment: str = "Insufficient information to determine."
    user_impact: str = "Insufficient information to determine."
    triage_decision: str = "Needs Info"
    triage_rationale: str = "Insufficient information to determine."
    regression_risk: str = "Insufficient information to determine."


class SeverityRecommendation(BaseModel):
    value: str = "Insufficient information to determine."
    matches_ticket_severity: bool = True
    justification: str = "Insufficient information to determine."


class PriorityRecommendation(BaseModel):
    value: str = "Insufficient information to determine."
    matches_ticket_priority: bool = True
    justification: str = "Insufficient information to determine."


class RootCauseHypothesis(BaseModel):
    hypothesis: str
    confidence: str = "Inference (low confidence)"
    supporting_facts: list[str] = Field(default_factory=list)
    verification_steps: list[str] = Field(default_factory=list)


class GeneratedTestCase(BaseModel):
    id: str
    category: Literal["Positive", "Negative", "Boundary", "Exploratory", "Regression"] | str
    title: str
    preconditions: str = "Insufficient information to determine."
    steps: list[str] = Field(default_factory=list)
    expected_result: str = "Insufficient information to determine."


class SelfValidationCheck(BaseModel):
    passed: bool = True
    notes: list[str] = Field(default_factory=list)


class TriageResult(BaseModel):
    """Validated triage + test case output with anti-hallucination audit fields."""

    verified_facts: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    ticket_summary: TicketSummaryOutput
    triage_report: TriageReportOutput
    recommended_severity: SeverityRecommendation
    recommended_priority: PriorityRecommendation
    root_cause_hypotheses: list[RootCauseHypothesis] = Field(default_factory=list)
    test_cases: list[GeneratedTestCase] = Field(default_factory=list)
    self_validation_check: SelfValidationCheck = Field(default_factory=SelfValidationCheck)
    provider_used: str = ""
    model_used: str = ""


def extract_json_object(raw_text: str) -> dict[str, Any]:
    """Extract and decode a JSON object from raw LLM output."""
    text = (raw_text or "").strip()
    if not text:
        raise TriageAgentError("LLM returned an empty response.")

    # Strip optional markdown code fences if the model wrapped JSON anyway.
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        text = fenced.group(1).strip()

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end <= start:
            raise TriageAgentError(f"Could not locate JSON object in LLM response: {text[:250]}")
        try:
            parsed = json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise TriageAgentError(f"Invalid JSON returned by LLM: {exc}") from exc

    if not isinstance(parsed, dict):
        raise TriageAgentError("Expected a JSON object from the LLM.")
    return parsed


def _call_groq(
    system_prompt: str,
    user_prompt: str,
    api_key: str,
    model_name: str,
    reasoning_effort: str = "medium",
) -> str:
    """Invoke Groq chat completions with JSON mode."""
    try:
        from groq import Groq
    except ImportError as exc:
        raise TriageAgentError(
            "The 'groq' package is not installed. Run: python -m pip install groq"
        ) from exc

    client = Groq(api_key=api_key)
    kwargs: dict[str, Any] = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": DEFAULT_TEMPERATURE,
        "response_format": {"type": "json_object"},
    }
    if "gpt-oss" in model_name.lower() and reasoning_effort in {"low", "medium", "high"}:
        kwargs["reasoning_effort"] = reasoning_effort

    try:
        response = client.chat.completions.create(**kwargs)
    except Exception as exc:
        raise TriageAgentError(f"Groq API call failed ({model_name}): {exc}") from exc

    choices = getattr(response, "choices", None) or []
    if not choices:
        raise TriageAgentError("Groq returned no completion choices.")
    return str(choices[0].message.content or "")


def _call_gemini(
    system_prompt: str,
    user_prompt: str,
    api_key: str,
    model_name: str,
) -> str:
    """Invoke Google Gemini via the google-genai SDK with JSON MIME type."""
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise TriageAgentError(
            "The 'google-genai' package is not installed. Run: python -m pip install google-genai"
        ) from exc

    client = genai.Client(api_key=api_key)
    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=DEFAULT_TEMPERATURE,
        response_mime_type="application/json",
    )
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=user_prompt,
            config=config,
        )
    except Exception as exc:
        raise TriageAgentError(f"Gemini API call failed ({model_name}): {exc}") from exc

    return str(getattr(response, "text", "") or "")


def triage_and_generate_test_cases(
    ticket: dict[str, Any],
    provider: str | None = None,
    model_name: str | None = None,
    api_key: str | None = None,
    extra_context: str = "",
    reasoning_effort: str = "medium",
) -> TriageResult:
    """Analyze a fetched Jira ticket and produce grounded triage + test cases."""
    selected_provider = get_llm_provider(provider)
    system_prompt = build_system_prompt()
    user_prompt = build_ticket_user_prompt(ticket, extra_context=extra_context)

    if selected_provider == "groq":
        resolved_key = get_groq_api_key(api_key)
        if not resolved_key:
            raise TriageAgentError("GROQ_API_KEY is missing or still set to a placeholder in .env.")
        resolved_model = get_groq_model(model_name)
        raw_output = _call_groq(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            api_key=resolved_key,
            model_name=resolved_model,
            reasoning_effort=reasoning_effort,
        )
    elif selected_provider == "gemini":
        resolved_key = get_gemini_api_key(api_key)
        if not resolved_key:
            raise TriageAgentError("GEMINI_API_KEY is missing or still set to a placeholder in .env.")
        resolved_model = get_gemini_model(model_name)
        raw_output = _call_gemini(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            api_key=resolved_key,
            model_name=resolved_model,
        )
    else:
        raise TriageAgentError(f"Unsupported LLM provider: {selected_provider}")

    payload = extract_json_object(raw_output)
    payload["provider_used"] = selected_provider
    payload["model_used"] = resolved_model

    try:
        return TriageResult.model_validate(payload)
    except ValidationError as exc:
        raise TriageAgentError(f"LLM output failed schema validation: {exc}") from exc


def format_triage_markdown(ticket: dict[str, Any], result: TriageResult) -> str:
    """Render a TriageResult into clean Markdown for export or Jira commenting."""
    lines = [
        f"# AI Bug Triage & Test Cases — {ticket.get('key', '')}",
        f"**Summary:** {ticket.get('summary', '')}",
        f"**Provider / Model:** {result.provider_used} (`{result.model_used}`)",
        "",
        "## 1. Ticket Summary & Classification",
        f"- **Concise Summary:** {result.ticket_summary.concise_summary}",
        f"- **Classification:** {result.ticket_summary.classification}",
        f"- **Affected Module:** {result.ticket_summary.affected_module}",
        f"- **Environment:** {result.ticket_summary.environment_snapshot}",
        "",
        "## 2. AI Triage Report",
        f"- **Decision:** {result.triage_report.triage_decision}",
        f"- **Reproducibility:** {result.triage_report.reproducibility_assessment}",
        f"- **User Impact:** {result.triage_report.user_impact}",
        f"- **Regression Risk:** {result.triage_report.regression_risk}",
        f"- **Rationale:** {result.triage_report.triage_rationale}",
        "",
        "## 3. Recommended Severity & Priority",
        f"- **Severity:** {result.recommended_severity.value} — {result.recommended_severity.justification}",
        f"- **Priority:** {result.recommended_priority.value} — {result.recommended_priority.justification}",
        "",
        "## 4. Root Cause Hypotheses",
    ]

    for idx, hyp in enumerate(result.root_cause_hypotheses, start=1):
        lines.append(f"### Hypothesis {idx} ({hyp.confidence})")
        lines.append(f"{hyp.hypothesis}")
        if hyp.supporting_facts:
            lines.append("- **Supporting Facts:** " + "; ".join(hyp.supporting_facts))
        if hyp.verification_steps:
            lines.append("- **Verification Steps:** " + "; ".join(hyp.verification_steps))

    lines.extend(["", "## 5. Generated Test Cases"])
    for tc in result.test_cases:
        lines.append(f"### {tc.id} [{tc.category}] — {tc.title}")
        lines.append(f"- **Preconditions:** {tc.preconditions}")
        lines.append("- **Steps:**")
        for step_idx, step in enumerate(tc.steps, start=1):
            clean_step = re.sub(r"^\d+[.)]\s*", "", step.strip())
            lines.append(f"  {step_idx}. {clean_step}")
        lines.append(f"- **Expected Result:** {tc.expected_result}")
        lines.append("")

    lines.extend(["## 6. Anti-Hallucination Audit", "### Verified Facts"])
    lines.extend(f"- {fact}" for fact in result.verified_facts)
    lines.append("### Missing / Unknown Information")
    lines.extend(f"- {item}" for item in result.missing_information)
    lines.append("### Self-Validation Check")
    lines.append(f"- **Passed:** {result.self_validation_check.passed}")
    lines.extend(f"- {note}" for note in result.self_validation_check.notes)

    return "\n".join(lines).strip()
