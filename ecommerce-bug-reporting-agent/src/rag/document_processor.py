"""Converts retrieved JiraBugTicket objects into structured LangChain Documents."""
from __future__ import annotations

import hashlib
from typing import Any

from langchain_core.documents import Document

from src.jira.jira_field_mapper import JiraBugTicket


def build_bug_document(bug: JiraBugTicket) -> Document:
    """Build a structured LangChain Document with strict resolved vs. unresolved separation."""
    component_str = ", ".join(bug.components) if bug.components else "Unspecified"

    sections = [
        f"Issue Key: {bug.issue_key}",
        f"Summary: {bug.summary}",
        f"Affected Area: {bug.affected_area or component_str}",
        f"Description: {bug.description}",
        f"Steps to Reproduce: {bug.steps_to_reproduce or 'Not provided'}",
        f"Expected Result: {bug.expected_result or 'Not provided'}",
        f"Actual Result: {bug.actual_result or 'Not provided'}",
    ]

    if bug.is_resolved:
        sections.append(f"Root Cause Analysis: {bug.root_cause_analysis or 'Not provided'}")
        sections.append(f"Resolution Details: {bug.resolution_details or 'Not provided'}")
    else:
        # Never treat an unresolved bug's missing RCA as a confirmed solution
        sections.append("Root Cause Analysis: Pending (Unresolved issue — no confirmed root cause)")
        sections.append("Resolution Details: Pending (Unresolved issue — no confirmed fix)")

    if bug.workaround:
        sections.append(f"Workaround: {bug.workaround}")

    page_content = "\n".join(sections)
    content_hash = hashlib.sha256(
        f"{page_content}|{bug.status}|{bug.priority}|{bug.updated_date}".encode("utf-8")
    ).hexdigest()

    metadata: dict[str, Any] = {
        "issue_key": bug.issue_key,
        "status": bug.status,
        "is_resolved": bool(bug.is_resolved),
        "priority": bug.priority or "Medium",
        "component": component_str,
        "affected_area": bug.affected_area or component_str,
        "rca_status": bug.rca_status or ("Completed" if bug.is_resolved else "Pending"),
        "created_date": bug.created_date,
        "updated_date": bug.updated_date,
        "reproducibility": bug.reproducibility or "Unspecified",
        "frequency": bug.frequency or "Unspecified",
        "content_hash": content_hash,
    }

    return Document(page_content=page_content, metadata=metadata)


def build_bug_documents(bugs: list[JiraBugTicket]) -> list[Document]:
    """Convert a list of JiraBugTicket instances into LangChain Documents."""
    return [build_bug_document(b) for b in bugs]
