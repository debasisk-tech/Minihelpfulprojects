"""FastAPI routes for previewing and creating new Jira bug tickets."""
from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.agent.bug_report_generator import (
    NewBugReportInput,
    StructuredBugReport,
    generate_structured_bug_report,
)
from src.api.routes import get_searcher
from src.jira.client import JiraClientError
from src.jira.jira_field_mapper import JiraBugTicket
from src.jira.jira_issue_creator import CreatedBugResponse, JiraIssueCreator
from src.rag.document_processor import build_bug_document

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/bugs", tags=["bug-creation"])


class CreateBugRequest(BaseModel):
    report: NewBugReportInput
    confirmed: bool = False


@lru_cache(maxsize=1)
def get_issue_creator() -> JiraIssueCreator:
    return JiraIssueCreator()


@router.post("/preview", response_model=StructuredBugReport)
def preview_bug_report(payload: NewBugReportInput) -> StructuredBugReport:
    """Validate form fields and return a structured bug report for user review."""
    return generate_structured_bug_report(payload)


@router.post("/create", response_model=CreatedBugResponse)
def create_bug_ticket(req: CreateBugRequest) -> CreatedBugResponse:
    """Create a Jira Bug issue only after explicit user confirmation."""
    if not req.confirmed:
        raise HTTPException(
            status_code=400,
            detail="Explicit user confirmation (confirmed=true) is required to create a Jira ticket.",
        )

    structured = generate_structured_bug_report(req.report)
    try:
        created = get_issue_creator().create_bug(structured, confirmed=True)
    except JiraClientError as exc:
        raise HTTPException(status_code=502, detail=f"Jira API error: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unexpected error creating Jira ticket: {exc}") from exc

    # P0: Keep ChromaDB vector store in sync immediately when a new ticket is created
    if created.created:
        try:
            now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            ticket = JiraBugTicket(
                issue_key=created.issue_key,
                summary=structured.summary,
                description=structured.description,
                status=created.status,
                priority=structured.priority,
                created_date=now_iso,
                updated_date=now_iso,
                steps_to_reproduce=structured.steps_to_reproduce,
                expected_result=structured.expected_result,
                actual_result=structured.actual_result,
                rca_status=structured.rca_status,
                environment=f"{structured.environment} | {structured.browser_os}".strip(" |"),
                affected_area=structured.affected_area,
                reproducibility=structured.reproducibility,
                frequency=structured.frequency,
            )
            doc = build_bug_document(ticket)
            searcher = get_searcher()
            vec = searcher.embedder.embed_texts([doc.page_content])
            searcher.vector_store.upsert_documents([doc], vec)
        except Exception as exc:
            logger.warning("Auto-indexing new ticket %s failed (non-fatal): %s", created.issue_key, exc)

    return created
