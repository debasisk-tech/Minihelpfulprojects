"""Unit tests for semantic search over resolved, unresolved, and all Jira bugs."""
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.jira.jira_field_mapper import JiraBugTicket
from src.rag.document_processor import build_bug_documents
from src.rag.embedding_service import EmbeddingService
from src.rag.semantic_search import SemanticBugSearch, canonicalize_summary
from src.rag.vector_store import BugVectorStore


def _seed_store(tmp_path: Path) -> tuple[BugVectorStore, MagicMock]:
    tickets = [
        JiraBugTicket(
            issue_key="MYNTRASYN-1",
            summary="Login redirect loop after sign-in",
            description="Users are redirected to login page.",
            status="Done",
            priority="High",
            components=["Authentication"],
            root_cause_analysis="Stale session cache entry",
            resolution_details="Invalidate cache on refresh",
            workaround="Clear browser cache",
        ),
        JiraBugTicket(
            issue_key="MYNTRASYN-2",
            summary="Wishlist items reappear after refresh",
            description="Removed wishlist items return on reload.",
            status="To Do",
            priority="Medium",
            components=["Wishlist"],
            workaround="Remove item twice",
        ),
    ]
    docs = build_bug_documents(tickets)
    mock_embedder = MagicMock(spec=EmbeddingService)
    # Distinct unit vectors for login vs wishlist
    vecs = [[1.0, 0.0], [0.0, 1.0]]
    mock_embedder.embed_query.return_value = [0.99, 0.01]

    store = BugVectorStore(persist_directory=tmp_path / "chroma", collection_name="test_search")
    store.upsert_documents(docs, vecs)
    return store, mock_embedder


def test_semantic_search_filters_resolved_and_hides_unconfirmed_rca(tmp_path: Path):
    store, mock_embedder = _seed_store(tmp_path)
    searcher = SemanticBugSearch(embedder=mock_embedder, vector_store=store)

    all_hits = searcher.search("login redirect", scope="all", top_k=5)
    assert len(all_hits) == 2
    assert all_hits[0].issue_key == "MYNTRASYN-1"
    assert all_hits[0].root_cause_analysis == "Stale session cache entry"
    assert all_hits[0].resolution_details == "Invalidate cache on refresh"

    # Unresolved bug must never expose RCA or resolution_details
    unres_hits = searcher.search("wishlist", scope="unresolved", top_k=5)
    assert len(unres_hits) == 1
    assert unres_hits[0].issue_key == "MYNTRASYN-2"
    assert unres_hits[0].root_cause_analysis is None
    assert unres_hits[0].resolution_details is None
    assert unres_hits[0].workaround == "Remove item twice"

    res_hits = searcher.search("login", scope="resolved", top_k=5)
    assert len(res_hits) == 1
    assert res_hits[0].is_resolved is True


def test_semantic_search_rejects_empty_query_or_invalid_scope(tmp_path: Path):
    store, mock_embedder = _seed_store(tmp_path)
    searcher = SemanticBugSearch(embedder=mock_embedder, vector_store=store)

    with pytest.raises(ValueError):
        searcher.search("   ")
    with pytest.raises(ValueError):
        searcher.search("login", scope="invalid")  # type: ignore[arg-type]


def test_semantic_search_collapses_near_duplicate_subjects(tmp_path: Path):
    assert (
        canonicalize_summary("[MYNTRA-014] [Search] Filter bug — case 014")
        == canonicalize_summary("[MYNTRA-194] [Search] Filter bug [Chrome 131 #2]")
    )

    tickets = [
        JiraBugTicket(issue_key="MYNTRASYN-14", summary="[MYNTRA-014] [Search] Filter bug — case 014", status="Done", priority="High"),
        JiraBugTicket(issue_key="MYNTRASYN-194", summary="[MYNTRA-194] [Search] Filter bug [Chrome 131 #2]", status="Done", priority="High"),
        JiraBugTicket(issue_key="MYNTRASYN-55", summary="[MYNTRA-055] [Checkout] Coupon bug — case 055", status="Done", priority="Medium"),
    ]
    docs = build_bug_documents(tickets)
    mock_embedder = MagicMock(spec=EmbeddingService)
    mock_embedder.embed_query.return_value = [1.0, 0.0]

    store = BugVectorStore(persist_directory=tmp_path / "chroma_dup", collection_name="test_dup")
    store.upsert_documents(docs, [[1.0, 0.0], [0.99, 0.1], [0.7, 0.7]])

    hits = SemanticBugSearch(embedder=mock_embedder, vector_store=store).search("filter bug", top_k=5)
    assert len(hits) == 2
    assert hits[0].issue_key == "MYNTRASYN-14"
    assert hits[0].similar_tickets == ["MYNTRASYN-194"]
    assert hits[1].issue_key == "MYNTRASYN-55"
