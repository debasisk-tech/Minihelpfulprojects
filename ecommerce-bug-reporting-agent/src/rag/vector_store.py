"""Persistent ChromaDB vector store for Jira bug embeddings and metadata."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import chromadb
from langchain_core.documents import Document

from src.utils.config import DATA_DIR

logger = logging.getLogger(__name__)

DEFAULT_CHROMA_DIR = DATA_DIR / "processed" / "chroma_bugs"
DEFAULT_COLLECTION_NAME = "myntra_jira_bugs"


class VectorStoreError(RuntimeError):
    """Raised when ChromaDB operations fail."""


class BugVectorStore:
    """Manages persistent ChromaDB storage with idempotent upsert by issue_key."""

    def __init__(
        self,
        persist_directory: str | Path = DEFAULT_CHROMA_DIR,
        collection_name: str = DEFAULT_COLLECTION_NAME,
    ) -> None:
        self.persist_directory = Path(persist_directory)
        self.collection_name = collection_name
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(self.persist_directory))
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        return int(self._collection.count())

    def get_existing_versions(self) -> dict[str, dict[str, str]]:
        """Return {issue_key: {'updated_date': ..., 'content_hash': ...}} for incremental sync."""
        total = self.count()
        if total == 0:
            return {}
        data = self._collection.get(include=["metadatas"])
        ids = data.get("ids") or []
        metas = data.get("metadatas") or []
        out: dict[str, dict[str, str]] = {}
        for doc_id, meta in zip(ids, metas):
            m = meta or {}
            out[str(doc_id)] = {
                "updated_date": str(m.get("updated_date", "")),
                "content_hash": str(m.get("content_hash", "")),
            }
        return out

    def upsert_documents(self, documents: list[Document], embeddings: list[list[float]]) -> int:
        """Upsert documents keyed by issue_key so re-indexing never creates duplicates."""
        if len(documents) != len(embeddings):
            raise VectorStoreError("documents and embeddings must have identical length.")
        if not documents:
            return 0

        try:
            ids = [str(doc.metadata["issue_key"]) for doc in documents]
            texts = [doc.page_content for doc in documents]
            metadatas = [dict(doc.metadata) for doc in documents]
            self._collection.upsert(
                ids=ids,
                documents=texts,
                embeddings=embeddings,
                metadatas=metadatas,
            )
            logger.info("Upserted %d bug vectors into collection '%s'.", len(ids), self.collection_name)
            return len(ids)
        except Exception as exc:
            raise VectorStoreError(f"ChromaDB upsert failed: {exc}") from exc

    def query(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Query top_k nearest bugs with optional ChromaDB metadata filter."""
        if self.count() == 0:
            return []
        kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": min(top_k, self.count()),
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            kwargs["where"] = where

        res = self._collection.query(**kwargs)
        ids = (res.get("ids") or [[]])[0]
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]

        hits: list[dict[str, Any]] = []
        for doc_id, text, meta, dist in zip(ids, docs, metas, dists):
            hits.append(
                {
                    "issue_key": doc_id,
                    "similarity": round(max(0.0, 1.0 - float(dist)), 4),
                    "document": text,
                    "metadata": meta or {},
                }
            )
        return hits
