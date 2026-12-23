"""End-to-end AI-powered bug triaging agent combining Groq extraction, ChromaDB search, and classification."""
from __future__ import annotations

import json
import logging
import re
import time
from typing import Any

from groq import Groq
from pydantic import BaseModel, Field

from src.agent.issue_classifier import ClassificationDecision, TriageCategory, classify_matches
from src.agent.response_generator import TriageRecommendation, generate_triage_recommendation
from src.rag.semantic_search import BugSearchMatch, SemanticBugSearch
from src.utils.config import get_groq_api_key, get_groq_model

logger = logging.getLogger(__name__)


class ExtractedProblem(BaseModel):
    """Structured problem attributes extracted from the user's natural-language report."""

    functional_area: str = "General"
    problem_category: str = "Functional Bug"
    expected_behavior: str = ""
    actual_behavior: str = ""
    keywords: list[str] = Field(default_factory=list)
    possible_severity: str = "Medium"


class TriageResult(BaseModel):
    """Full structured JSON output of the bug triaging workflow."""

    problem_description: str
    extracted_problem: ExtractedProblem
    category: TriageCategory
    recommendation: TriageRecommendation
    matches: list[BugSearchMatch] = Field(default_factory=list)
    resolved_threshold: float
    unresolved_threshold: float
    llm_tokens: int = 0
    latency_ms: float = 0.0


class BugTriageAgent:
    """Orchestrates Step 1 (input) -> Step 2 (LLM extract) -> Step 3 (ChromaDB) -> Step 4 (classify & respond)."""

    def __init__(
        self,
        searcher: SemanticBugSearch | None = None,
        groq_client: Groq | None = None,
        model: str | None = None,
    ) -> None:
        self.searcher = searcher or SemanticBugSearch()
        self.model = model or get_groq_model()
        self._last_tokens: int = 0
        if groq_client is not None:
            self._groq: Groq | None = groq_client
        else:
            key = get_groq_api_key()
            self._groq = Groq(api_key=key) if key else None

    def extract_problem_details(self, problem_description: str) -> ExtractedProblem:
        """Step 2: Extract structured attributes using Groq LLM (with safe fallback)."""
        if self._groq is None:
            words = [w.strip(".,!?") for w in problem_description.split() if len(w) > 4][:6]
            return ExtractedProblem(actual_behavior=problem_description, keywords=words)

        prompt = (
            "Analyze the following e-commerce (Myntra) bug report and return ONLY a valid JSON object "
            "with these exact keys:\n"
            '  "functional_area" (e.g. Login & Authentication, Checkout, Payments, Wishlist, Search, Orders),\n'
            '  "problem_category" (e.g. Session Management, UI/UX, Payment Callback, State Sync, Performance),\n'
            '  "expected_behavior" (short sentence),\n'
            '  "actual_behavior" (short sentence),\n'
            '  "keywords" (list of 4-6 concise search keywords),\n'
            '  "possible_severity" (one of: Critical, High, Medium, Low).\n\n'
            f"Bug report:\n{problem_description}"
        )
        try:
            resp = self._groq.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                max_tokens=400,
            )
            usage = getattr(resp, "usage", None)
            self._last_tokens += int(getattr(usage, "total_tokens", 0) or 0) if usage else 0
            raw = (resp.choices[0].message.content or "").strip()
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            data: dict[str, Any] = json.loads(match.group(0) if match else raw)
            return ExtractedProblem(
                functional_area=str(data.get("functional_area") or "General"),
                problem_category=str(data.get("problem_category") or "Functional Bug"),
                expected_behavior=str(data.get("expected_behavior") or ""),
                actual_behavior=str(data.get("actual_behavior") or problem_description),
                keywords=[str(k) for k in (data.get("keywords") or [])][:8],
                possible_severity=str(data.get("possible_severity") or "Medium"),
            )
        except Exception as exc:
            logger.warning("LLM extraction fallback triggered: %s", type(exc).__name__)
            words = [w.strip(".,!?") for w in problem_description.split() if len(w) > 4][:6]
            return ExtractedProblem(actual_behavior=problem_description, keywords=words)

    def triage(
        self,
        problem_description: str,
        top_k: int = 5,
        resolved_threshold: float | None = None,
        unresolved_threshold: float | None = None,
    ) -> TriageResult:
        """Execute the 4-step triaging workflow and log the decision."""
        t0 = time.perf_counter()
        self._last_tokens = 0
        cleaned = problem_description.strip()
        if not cleaned:
            raise ValueError("Problem description must not be empty.")

        # Step 2: LLM structured extraction
        extracted = self.extract_problem_details(cleaned)

        # Step 3: Balanced semantic search across resolved + unresolved to prevent bucket starvation
        enriched_query = f"{cleaned} | Area: {extracted.functional_area} | Keywords: {', '.join(extracted.keywords)}"
        res_hits = self.searcher.search(enriched_query, scope="resolved", top_k=top_k)
        unres_hits = self.searcher.search(enriched_query, scope="unresolved", top_k=top_k)
        by_key: dict[str, BugSearchMatch] = {}
        for hit in [*res_hits, *unres_hits]:
            prev = by_key.get(hit.issue_key)
            if prev is None or hit.similarity_score > prev.similarity_score:
                by_key[hit.issue_key] = hit
        if not by_key:
            for hit in self.searcher.search(enriched_query, scope="all", top_k=top_k):
                by_key[hit.issue_key] = hit
        matches = sorted(by_key.values(), key=lambda m: m.similarity_score, reverse=True)[:top_k]

        # Step 4: Classify into Category A / B / C & generate grounded recommendation
        decision: ClassificationDecision = classify_matches(
            matches,
            resolved_threshold=resolved_threshold,
            unresolved_threshold=unresolved_threshold,
        )
        recommendation = generate_triage_recommendation(
            problem_description=cleaned,
            decision=decision,
            groq_client=self._groq,
            model=self.model,
        )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        logger.info(
            "Triage decision: category=%s | primary=%s | refs=%s | top_score=%.3f | llm_tokens=%d | latency_ms=%.1f",
            recommendation.category.value,
            recommendation.primary_issue_key or "None",
            recommendation.referenced_tickets,
            matches[0].similarity_score if matches else 0.0,
            self._last_tokens,
            latency_ms,
        )

        return TriageResult(
            problem_description=cleaned,
            extracted_problem=extracted,
            category=recommendation.category,
            recommendation=recommendation,
            matches=matches,
            resolved_threshold=decision.resolved_threshold,
            unresolved_threshold=decision.unresolved_threshold,
            llm_tokens=self._last_tokens,
            latency_ms=latency_ms,
        )
