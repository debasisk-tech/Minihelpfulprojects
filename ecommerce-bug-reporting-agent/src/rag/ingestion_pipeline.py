"""Incremental Jira -> LangChain Document -> SentenceTransformer -> ChromaDB pipeline."""
from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.jira.jira_retriever import JiraRetriever
from src.rag.document_processor import build_bug_documents
from src.rag.embedding_service import EmbeddingService
from src.rag.vector_store import BugVectorStore

logger = logging.getLogger(__name__)


@dataclass
class IngestionStats:
    total_fetched: int
    resolved_fetched: int
    unresolved_fetched: int
    indexed_or_updated: int
    skipped_unchanged: int
    total_in_store: int


class RagIngestionPipeline:
    """Orchestrates incremental indexing of Jira bugs into ChromaDB."""

    def __init__(
        self,
        retriever: JiraRetriever | None = None,
        embedder: EmbeddingService | None = None,
        vector_store: BugVectorStore | None = None,
    ) -> None:
        self.retriever = retriever or JiraRetriever()
        self.embedder = embedder or EmbeddingService()
        self.vector_store = vector_store or BugVectorStore()

    def run(self, project_key: str | None = None, force_reindex: bool = False) -> IngestionStats:
        """Fetch Jira bugs and incrementally upsert new or updated tickets."""
        retrieval = self.retriever.fetch_all_bugs(project_key=project_key)
        all_docs = build_bug_documents(retrieval.all_bugs)

        if force_reindex:
            docs_to_index = all_docs
        else:
            existing = self.vector_store.get_existing_versions()
            docs_to_index = []
            for doc in all_docs:
                key = str(doc.metadata["issue_key"])
                prev = existing.get(key)
                if (
                    prev is None
                    or prev.get("updated_date") != str(doc.metadata.get("updated_date", ""))
                    or prev.get("content_hash") != str(doc.metadata.get("content_hash", ""))
                ):
                    docs_to_index.append(doc)

        skipped = len(all_docs) - len(docs_to_index)
        indexed = 0
        if docs_to_index:
            embeddings = self.embedder.embed_texts([d.page_content for d in docs_to_index])
            indexed = self.vector_store.upsert_documents(docs_to_index, embeddings)

        stats = IngestionStats(
            total_fetched=len(retrieval.all_bugs),
            resolved_fetched=len(retrieval.resolved_bugs),
            unresolved_fetched=len(retrieval.unresolved_bugs),
            indexed_or_updated=indexed,
            skipped_unchanged=skipped,
            total_in_store=self.vector_store.count(),
        )
        logger.info(
            "RAG ingestion complete: fetched=%d, indexed=%d, skipped=%d, store_total=%d",
            stats.total_fetched,
            stats.indexed_or_updated,
            stats.skipped_unchanged,
            stats.total_in_store,
        )
        return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Run incremental Jira -> ChromaDB RAG ingestion.")
    parser.add_argument("--project-key", type=str, default=None, help="Optional Jira project key override.")
    parser.add_argument("--force", action="store_true", help="Re-index all tickets even if unchanged.")
    parser.add_argument("--verbose", action="store_true", help="Enable INFO logging.")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )

    stats = RagIngestionPipeline().run(project_key=args.project_key, force_reindex=args.force)
    print(
        f"RAG Ingestion complete: fetched={stats.total_fetched} "
        f"(resolved={stats.resolved_fetched}, unresolved={stats.unresolved_fetched}), "
        f"indexed={stats.indexed_or_updated}, skipped={stats.skipped_unchanged}, "
        f"total_in_chroma={stats.total_in_store}"
    )


if __name__ == "__main__":
    main()
