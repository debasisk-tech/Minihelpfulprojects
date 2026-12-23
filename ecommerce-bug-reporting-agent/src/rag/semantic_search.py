"""Semantic search over the Jira bug ChromaDB knowledge base."""
from __future__ import annotations

import argparse
import logging
import re
import sys
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.rag.embedding_service import EmbeddingService
from src.rag.vector_store import BugVectorStore

logger = logging.getLogger(__name__)

SearchScope = Literal["all", "resolved", "unresolved"]


class BugSearchMatch(BaseModel):
    """Structured search hit returned for a natural-language bug query."""

    issue_key: str
    summary: str
    status: str
    priority: str
    similarity_score: float
    is_resolved: bool
    component: str = ""
    affected_area: str = ""
    frequency: str = ""
    reproducibility: str = ""
    root_cause_analysis: str | None = None
    resolution_details: str | None = None
    workaround: str | None = None
    similar_tickets: list[str] = Field(default_factory=list)


def _extract_field_from_document(doc_text: str, prefix: str) -> str:
    target = f"{prefix}:"
    for line in doc_text.splitlines():
        if line.startswith(target):
            return line[len(target) :].strip()
    return ""


def canonicalize_summary(summary: str) -> str:
    """Strip ticket prefixes, case suffixes, and environment tags to group near-duplicates."""
    text = re.sub(r"^\[[A-Z]+-\d+\]\s*", "", summary.strip())
    text = re.sub(r"\s*[—-]\s*case\s+\d+\s*$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*\[[^\]]*#\d+\]\s*$", "", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def _keyword_overlap_score(query: str, doc_text: str) -> float:
    """Compute lightweight normalized keyword/error-code overlap in [0.0, 1.0]."""
    q_tokens = {t for t in re.findall(r"[a-z0-9]{3,}", query.lower())}
    if not q_tokens:
        return 0.0
    d_tokens = {t for t in re.findall(r"[a-z0-9]{3,}", doc_text.lower())}
    return len(q_tokens & d_tokens) / len(q_tokens)


class SemanticBugSearch:
    """Queries ChromaDB for semantically similar Jira bugs with status filtering."""

    def __init__(
        self,
        embedder: EmbeddingService | None = None,
        vector_store: BugVectorStore | None = None,
    ) -> None:
        self.embedder = embedder or EmbeddingService()
        self.vector_store = vector_store or BugVectorStore()

    def search(
        self,
        query: str,
        scope: SearchScope = "all",
        top_k: int = 5,
        deduplicate: bool = True,
    ) -> list[BugSearchMatch]:
        """Search for top_k similar bugs in 'resolved', 'unresolved', or 'all' scope."""
        cleaned_query = query.strip()
        if not cleaned_query:
            raise ValueError("Search query must not be empty.")

        where: dict[str, Any] | None = None
        if scope == "resolved":
            where = {"is_resolved": True}
        elif scope == "unresolved":
            where = {"is_resolved": False}
        elif scope != "all":
            raise ValueError(f"Invalid search scope '{scope}'. Use 'all', 'resolved', or 'unresolved'.")

        query_vec = self.embedder.embed_query(cleaned_query)
        fetch_k = min(max(top_k * 5, 25), 50) if deduplicate else min(max(top_k * 2, top_k), 20)
        raw_hits = self.vector_store.query(query_embedding=query_vec, top_k=fetch_k, where=where)

        matches: list[BugSearchMatch] = []
        for hit in raw_hits:
            meta = hit.get("metadata") or {}
            doc_text = str(hit.get("document") or "")
            is_resolved = bool(meta.get("is_resolved", False))
            dense_score = float(hit.get("similarity", 0.0))
            kw_score = _keyword_overlap_score(cleaned_query, doc_text)
            hybrid_score = round(min(1.0, 0.85 * dense_score + 0.15 * kw_score), 4)

            summary = _extract_field_from_document(doc_text, "Summary")
            workaround = _extract_field_from_document(doc_text, "Workaround") or None

            # Only expose RCA and Resolution Details when the bug is confirmed resolved
            rca: str | None = None
            resolution: str | None = None
            if is_resolved:
                rca_raw = _extract_field_from_document(doc_text, "Root Cause Analysis")
                res_raw = _extract_field_from_document(doc_text, "Resolution Details")
                rca = rca_raw if rca_raw and "not provided" not in rca_raw.lower() else None
                resolution = res_raw if res_raw and "not provided" not in res_raw.lower() else None

            matches.append(
                BugSearchMatch(
                    issue_key=str(hit.get("issue_key", "")),
                    summary=summary,
                    status=str(meta.get("status", "")),
                    priority=str(meta.get("priority", "")),
                    similarity_score=hybrid_score,
                    is_resolved=is_resolved,
                    component=str(meta.get("component", "")),
                    affected_area=str(meta.get("affected_area", "")),
                    frequency=str(meta.get("frequency", "")),
                    reproducibility=str(meta.get("reproducibility", "")),
                    root_cause_analysis=rca,
                    resolution_details=resolution,
                    workaround=workaround,
                )
            )
        matches.sort(key=lambda m: m.similarity_score, reverse=True)
        if not deduplicate:
            return matches[:top_k]

        grouped: dict[tuple[str, bool], BugSearchMatch] = {}
        for match in matches:
            group_key = (canonicalize_summary(match.summary), match.is_resolved)
            if group_key not in grouped:
                grouped[group_key] = match
            else:
                grouped[group_key].similar_tickets.append(match.issue_key)

        return list(grouped.values())[:top_k]


def _run_demo() -> None:
    searcher = SemanticBugSearch()
    sample_queries = [
        ("Users are redirected back to login page after signing in", "resolved"),
        ("Wishlist items reappear after refreshing the page", "unresolved"),
        ("UPI payment fails or spins during checkout", "all"),
    ]
    for query, scope in sample_queries:
        print(f"\n=== Query: '{query}' | scope={scope} ===")
        hits = searcher.search(query, scope=scope, top_k=5)
        for i, h in enumerate(hits, 1):
            print(f"{i}. [{h.issue_key}] ({h.status} | {h.priority} | score={h.similarity_score}) {h.summary}")
            if h.root_cause_analysis:
                print(f"   RCA: {h.root_cause_analysis}")
            if h.resolution_details:
                print(f"   Fix: {h.resolution_details}")
            if h.workaround:
                print(f"   Workaround: {h.workaround}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Semantic search over Myntra Jira bugs in ChromaDB.")
    parser.add_argument("--query", type=str, default=None, help="Natural-language bug description.")
    parser.add_argument("--scope", type=str, default="all", choices=["all", "resolved", "unresolved"])
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    if not args.query:
        _run_demo()
        return

    hits = SemanticBugSearch().search(args.query, scope=args.scope, top_k=args.top_k)  # type: ignore[arg-type]
    for i, h in enumerate(hits, 1):
        print(f"{i}. [{h.issue_key}] ({h.status} | {h.priority} | score={h.similarity_score}) {h.summary}")


if __name__ == "__main__":
    main()
