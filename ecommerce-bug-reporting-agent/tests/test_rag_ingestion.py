"""Unit tests for RAG document processing, ChromaDB vector store, and incremental ingestion."""
from pathlib import Path
from unittest.mock import MagicMock

from src.jira.jira_field_mapper import JiraBugTicket
from src.jira.jira_retriever import JiraRetriever, RetrievalResult
from src.rag.document_processor import build_bug_document
from src.rag.embedding_service import EmbeddingService
from src.rag.ingestion_pipeline import RagIngestionPipeline
from src.rag.vector_store import BugVectorStore


def _ticket(key: str, status: str, updated: str = "2026-01-02", rca: str = "", res: str = "") -> JiraBugTicket:
    return JiraBugTicket(
        issue_key=key,
        summary=f"Bug {key}",
        description="Checkout failure",
        status=status,
        priority="High",
        components=["Checkout"],
        created_date="2026-01-01",
        updated_date=updated,
        steps_to_reproduce="Click Pay",
        expected_result="Payment succeeds",
        actual_result="Error 500",
        root_cause_analysis=rca,
        resolution_details=res,
        workaround="Retry",
        rca_status="Completed" if status == "Done" else "Pending",
        affected_area="Payments",
        reproducibility="Always",
        frequency="Frequent",
    )


def test_document_processor_distinguishes_resolved_vs_unresolved():
    res_doc = build_bug_document(_ticket("MYNTRASYN-1", "Done", rca="Null pointer", res="Added guard"))
    unres_doc = build_bug_document(_ticket("MYNTRASYN-2", "To Do"))

    assert res_doc.metadata["is_resolved"] is True
    assert "Root Cause Analysis: Null pointer" in res_doc.page_content
    assert "Resolution Details: Added guard" in res_doc.page_content

    assert unres_doc.metadata["is_resolved"] is False
    assert "no confirmed root cause" in unres_doc.page_content
    assert "no confirmed fix" in unres_doc.page_content


def test_incremental_ingestion_skips_unchanged_and_avoids_duplicates(tmp_path: Path):
    t1 = _ticket("MYNTRASYN-1", "Done", updated="2026-01-02", rca="RCA1", res="Fix1")
    t2 = _ticket("MYNTRASYN-2", "To Do", updated="2026-01-02")

    mock_retriever = MagicMock(spec=JiraRetriever)
    mock_retriever.fetch_all_bugs.return_value = RetrievalResult(
        project_key="MYNTRASYN",
        all_bugs=[t1, t2],
        resolved_bugs=[t1],
        unresolved_bugs=[t2],
        pages_fetched=1,
    )

    mock_embedder = MagicMock(spec=EmbeddingService)
    mock_embedder.embed_texts.side_effect = lambda texts: [[0.1, 0.2, 0.3] for _ in texts]

    store = BugVectorStore(persist_directory=tmp_path / "chroma", collection_name="test_bugs")
    pipeline = RagIngestionPipeline(retriever=mock_retriever, embedder=mock_embedder, vector_store=store)

    # First run indexes both
    s1 = pipeline.run()
    assert s1.indexed_or_updated == 2
    assert s1.skipped_unchanged == 0
    assert s1.total_in_store == 2

    # Second run skips both unchanged tickets
    s2 = pipeline.run()
    assert s2.indexed_or_updated == 0
    assert s2.skipped_unchanged == 2
    assert s2.total_in_store == 2

    # Updating t2 triggers re-index of only t2 without creating duplicates
    t2_updated = _ticket("MYNTRASYN-2", "Done", updated="2026-01-05", rca="Fixed timeout", res="Increased pool")
    mock_retriever.fetch_all_bugs.return_value = RetrievalResult(
        project_key="MYNTRASYN",
        all_bugs=[t1, t2_updated],
        resolved_bugs=[t1, t2_updated],
        unresolved_bugs=[],
        pages_fetched=1,
    )
    s3 = pipeline.run()
    assert s3.indexed_or_updated == 1
    assert s3.skipped_unchanged == 1
    assert s3.total_in_store == 2

    # Metadata filter returns only resolved tickets
    hits = store.query([0.1, 0.2, 0.3], top_k=5, where={"is_resolved": True})
    assert len(hits) == 2
