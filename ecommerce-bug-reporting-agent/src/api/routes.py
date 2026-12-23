"""FastAPI routes for semantic bug search and health checks."""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.agent.bug_triage_agent import BugTriageAgent, TriageResult
from src.rag.semantic_search import BugSearchMatch, SemanticBugSearch
from src.utils.config import get_jira_config

router = APIRouter()


class BugSearchRequest(BaseModel):
    description: str = Field(..., min_length=3, description="Natural-language bug description")
    scope: Literal["all", "resolved", "unresolved"] = "all"
    top_k: int = Field(default=5, ge=1, le=20)
    min_similarity: float = Field(default=0.35, ge=0.0, le=1.0)


class BugSearchResponse(BaseModel):
    query: str
    scope: str
    relevant_found: bool
    recommend_new_ticket: bool
    matches: list[BugSearchMatch]


@lru_cache(maxsize=1)
def get_searcher() -> SemanticBugSearch:
    """Lazily initialize and cache the SemanticBugSearch service."""
    return SemanticBugSearch()


@lru_cache(maxsize=1)
def get_triage_agent() -> BugTriageAgent:
    """Lazily initialize and cache the BugTriageAgent."""
    return BugTriageAgent(searcher=get_searcher())


class TriageRequest(BaseModel):
    description: str = Field(..., min_length=3, description="Natural-language bug description")
    top_k: int = Field(default=5, ge=1, le=20)
    resolved_threshold: float = Field(default=0.40, ge=0.0, le=1.0)
    unresolved_threshold: float = Field(default=0.40, ge=0.0, le=1.0)


@router.get("/health")
def health() -> dict:
    cfg = get_jira_config()
    try:
        count = get_searcher().vector_store.count()
    except Exception:
        count = 0
    return {
        "status": "ok",
        "project_key": cfg.project_key,
        "indexed_bugs": count,
    }


@router.post("/api/bugs/search", response_model=BugSearchResponse)
def search_bugs(req: BugSearchRequest) -> BugSearchResponse:
    try:
        matches = get_searcher().search(
            query=req.description,
            scope=req.scope,
            top_k=req.top_k,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Search failed: {exc}") from exc

    relevant_found = any(m.similarity_score >= req.min_similarity for m in matches)
    return BugSearchResponse(
        query=req.description,
        scope=req.scope,
        relevant_found=relevant_found,
        recommend_new_ticket=not relevant_found,
        matches=matches,
    )


@router.post("/api/bugs/triage", response_model=TriageResult)
def triage_bug(req: TriageRequest) -> TriageResult:
    """Run the full AI-powered bug triaging workflow (extract -> search -> classify -> recommend)."""
    try:
        return get_triage_agent().triage(
            problem_description=req.description,
            top_k=req.top_k,
            resolved_threshold=req.resolved_threshold,
            unresolved_threshold=req.unresolved_threshold,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Triaging failed: {exc}") from exc
