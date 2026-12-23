"""Grounded LLM + template response generator for triaged bug recommendations."""
from __future__ import annotations

import json
import logging
import re

from groq import Groq
from pydantic import BaseModel, Field

from src.agent.issue_classifier import ClassificationDecision, TriageCategory

logger = logging.getLogger(__name__)


class TriageRecommendation(BaseModel):
    """Structured recommendation returned to the API and UI."""

    category: TriageCategory
    headline: str
    explanation: str
    primary_issue_key: str | None = None
    current_status: str | None = None
    root_cause_analysis: str | None = None
    resolution_details: str | None = None
    workaround: str | None = None
    referenced_tickets: list[str] = Field(default_factory=list)
    offer_new_bug_report: bool = False


def _llm_explain_relation(
    client: Groq,
    model: str,
    problem_description: str,
    decision: ClassificationDecision,
) -> tuple[bool, str | None]:
    """Use Groq LLM to verify relevance and explain how the Jira ticket relates to the user's report."""
    primary = decision.primary_match
    if primary is None:
        return False, None

    refs = ", ".join(decision.referenced_tickets)
    if decision.category == TriageCategory.EXISTING_RESOLVED_BUG:
        prompt = (
            "You are a senior e-commerce QA triage assistant for a hypothetical Myntra case study.\n"
            f"User reported issue:\n{problem_description}\n\n"
            f"Best matching RESOLVED Jira ticket: {primary.issue_key} (Status: {primary.status}, "
            f"Similarity: {primary.similarity_score:.2f})\n"
            f"Summary: {primary.summary}\n"
            f"Confirmed RCA: {primary.root_cause_analysis or 'Not provided'}\n"
            f"Confirmed Resolution: {primary.resolution_details or 'Not provided'}\n"
            f"Other related Jira keys: {refs}\n\n"
            "First, decide whether the user's issue is genuinely the same or closely related problem "
            f"as {primary.issue_key}. Set \"is_related\" to false if they involve different platforms, "
            "features, or error symptoms (even if they share generic words like 'order' or 'app').\n"
            "Return ONLY a valid JSON object with two keys:\n"
            '  "is_related": true or false,\n'
            '  "explanation": "If true, 2-3 concise sentences explaining the match and referencing the Jira key(s) '
            'without inventing any RCA or resolution. If false, start with: '
            '\'I couldn\\\'t find a matching Jira bug for your issue.\' and briefly state why '
            f'{primary.issue_key} is unrelated."'
        )
    else:
        prompt = (
            "You are a senior e-commerce QA triage assistant for a hypothetical Myntra case study.\n"
            f"User reported issue:\n{problem_description}\n\n"
            f"Best matching UNRESOLVED Jira ticket: {primary.issue_key} (Status: {primary.status}, "
            f"Similarity: {primary.similarity_score:.2f})\n"
            f"Summary: {primary.summary}\n"
            f"Other related Jira keys: {refs}\n\n"
            "First, decide whether the user's issue is genuinely the same or closely related problem "
            f"as {primary.issue_key}. Set \"is_related\" to false if they involve different platforms, "
            "features, or error symptoms.\n"
            "Return ONLY a valid JSON object with two keys:\n"
            '  "is_related": true or false,\n'
            '  "explanation": "If true, 2 concise sentences explaining this appears already reported under '
            f'{primary.issue_key} ({primary.status}) and is under investigation (do NOT invent RCA/resolution). '
            'If false, start with: \'I couldn\\\'t find a matching Jira bug for your issue.\' and briefly '
            f'state why {primary.issue_key} is unrelated."'
        )

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=260,
        )
        raw = (resp.choices[0].message.content or "").strip()
        if not raw:
            return True, None
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(0))
                is_related = bool(data.get("is_related", True))
                explanation = str(data.get("explanation") or "").strip() or None
                return is_related, explanation
            except json.JSONDecodeError:
                pass
        return True, raw
    except Exception as exc:
        logger.warning("LLM explanation fallback triggered: %s", type(exc).__name__)
        return True, None


def _build_unmatched_recommendation(
    decision: ClassificationDecision,
    custom_explanation: str | None = None,
) -> TriageRecommendation:
    """Build a Category C recommendation offering to report a new bug."""
    closest_note = (
        f" Closest candidates checked: {', '.join(decision.referenced_tickets)}."
        if decision.referenced_tickets
        else ""
    )
    explanation = custom_explanation or (
        "I couldn't find a matching Jira bug for your issue. "
        "No existing resolved or unresolved Jira ticket sufficiently matched your report "
        f"(resolved >= {decision.resolved_threshold:.2f}, unresolved >= {decision.unresolved_threshold:.2f}). "
        "You can report this as a new bug." + closest_note
    )
    return TriageRecommendation(
        category=TriageCategory.NEW_OR_UNMATCHED_BUG,
        headline="No Matching Jira Bug Found — Recommend Reporting a New Bug",
        explanation=explanation,
        primary_issue_key=None,
        current_status=None,
        root_cause_analysis=None,
        resolution_details=None,
        workaround=None,
        referenced_tickets=decision.referenced_tickets,
        offer_new_bug_report=True,
    )


def generate_triage_recommendation(
    problem_description: str,
    decision: ClassificationDecision,
    groq_client: Groq | None = None,
    model: str = "openai/gpt-oss-120b",
) -> TriageRecommendation:
    """Build a strictly grounded TriageRecommendation from ClassificationDecision."""
    primary = decision.primary_match

    if decision.category == TriageCategory.EXISTING_RESOLVED_BUG and primary is not None:
        is_related, llm_text = (
            _llm_explain_relation(groq_client, model, problem_description, decision)
            if groq_client is not None
            else (True, None)
        )
        if not is_related:
            return _build_unmatched_recommendation(decision, custom_explanation=llm_text)
        explanation = llm_text or (
            f"Your reported issue closely matches resolved ticket {primary.issue_key} "
            f"(similarity {primary.similarity_score:.2f}). "
            f"Related Jira references: {', '.join(decision.referenced_tickets)}."
        )
        return TriageRecommendation(
            category=decision.category,
            headline=f"Matched Resolved Jira Bug: {primary.issue_key}",
            explanation=explanation,
            primary_issue_key=primary.issue_key,
            current_status=primary.status,
            root_cause_analysis=primary.root_cause_analysis,
            resolution_details=primary.resolution_details,
            workaround=primary.workaround,
            referenced_tickets=decision.referenced_tickets,
            offer_new_bug_report=False,
        )

    if decision.category == TriageCategory.EXISTING_UNRESOLVED_BUG and primary is not None:
        is_related, llm_text = (
            _llm_explain_relation(groq_client, model, problem_description, decision)
            if groq_client is not None
            else (True, None)
        )
        if not is_related:
            return _build_unmatched_recommendation(decision, custom_explanation=llm_text)
        explanation = llm_text or (
            f"This issue is already reported under {primary.issue_key} "
            f"(Status: {primary.status}, similarity {primary.similarity_score:.2f}) "
            "and is currently under investigation. No confirmed resolution is available yet."
        )
        return TriageRecommendation(
            category=decision.category,
            headline=f"Already Reported & Under Investigation: {primary.issue_key} ({primary.status})",
            explanation=explanation,
            primary_issue_key=primary.issue_key,
            current_status=primary.status,
            root_cause_analysis=None,
            resolution_details=None,
            workaround=primary.workaround,
            referenced_tickets=decision.referenced_tickets,
            offer_new_bug_report=False,
        )

    # Category C: New or Unmatched Bug
    return _build_unmatched_recommendation(decision)
