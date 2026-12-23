"""Classifies semantic search hits into Category A, B, or C with configurable thresholds."""
from __future__ import annotations

import os
from enum import Enum

from pydantic import BaseModel, Field

from src.rag.semantic_search import BugSearchMatch


class TriageCategory(str, Enum):
    EXISTING_RESOLVED_BUG = "Category A: Existing Resolved Bug"
    EXISTING_UNRESOLVED_BUG = "Category B: Existing Unresolved Bug"
    NEW_OR_UNMATCHED_BUG = "Category C: New or Unmatched Bug"


class ClassificationDecision(BaseModel):
    """Result of classifying retrieved Jira matches against similarity thresholds."""

    category: TriageCategory
    primary_match: BugSearchMatch | None = None
    related_matches: list[BugSearchMatch] = Field(default_factory=list)
    referenced_tickets: list[str] = Field(default_factory=list)
    resolved_threshold: float
    unresolved_threshold: float


def get_similarity_thresholds(
    resolved_override: float | None = None,
    unresolved_override: float | None = None,
) -> tuple[float, float]:
    """Read configurable similarity thresholds from arguments or environment."""
    res_t = (
        resolved_override
        if resolved_override is not None
        else float(os.getenv("TRIAGE_RESOLVED_THRESHOLD", "0.40"))
    )
    unres_t = (
        unresolved_override
        if unresolved_override is not None
        else float(os.getenv("TRIAGE_UNRESOLVED_THRESHOLD", "0.40"))
    )
    return res_t, unres_t


def classify_matches(
    matches: list[BugSearchMatch],
    resolved_threshold: float | None = None,
    unresolved_threshold: float | None = None,
) -> ClassificationDecision:
    """Classify Jira matches into Category A (Resolved), B (Unresolved), or C (New)."""
    res_t, unres_t = get_similarity_thresholds(resolved_threshold, unresolved_threshold)

    resolved_hits = sorted(
        [m for m in matches if m.is_resolved and m.similarity_score >= res_t],
        key=lambda m: m.similarity_score,
        reverse=True,
    )
    unresolved_hits = sorted(
        [m for m in matches if not m.is_resolved and m.similarity_score >= unres_t],
        key=lambda m: m.similarity_score,
        reverse=True,
    )

    if resolved_hits:
        primary = resolved_hits[0]
        related = [m for m in matches if m.issue_key != primary.issue_key and m.similarity_score >= min(res_t, unres_t)]
        refs = [primary.issue_key, *[m.issue_key for m in related]]
        return ClassificationDecision(
            category=TriageCategory.EXISTING_RESOLVED_BUG,
            primary_match=primary,
            related_matches=related,
            referenced_tickets=refs,
            resolved_threshold=res_t,
            unresolved_threshold=unres_t,
        )

    if unresolved_hits:
        primary = unresolved_hits[0]
        related = [m for m in matches if m.issue_key != primary.issue_key and m.similarity_score >= unres_t]
        refs = [primary.issue_key, *[m.issue_key for m in related]]
        return ClassificationDecision(
            category=TriageCategory.EXISTING_UNRESOLVED_BUG,
            primary_match=primary,
            related_matches=related,
            referenced_tickets=refs,
            resolved_threshold=res_t,
            unresolved_threshold=unres_t,
        )

    return ClassificationDecision(
        category=TriageCategory.NEW_OR_UNMATCHED_BUG,
        primary_match=None,
        related_matches=[],
        referenced_tickets=[m.issue_key for m in matches[:3]],
        resolved_threshold=res_t,
        unresolved_threshold=unres_t,
    )
