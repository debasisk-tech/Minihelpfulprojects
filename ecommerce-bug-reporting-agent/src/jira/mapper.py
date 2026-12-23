"""Maps CSV BugRecord instances into Jira Cloud REST API v3 payloads (with ADF)."""
from __future__ import annotations

import re
from typing import Any

from src.tools.dataset_loader import BugRecord
from src.utils.config import JiraConfig

PRIORITY_MAP = {
    "critical": "Highest",
    "blocker": "Highest",
    "p0": "Highest",
    "highest": "Highest",
    "high": "High",
    "p1": "High",
    "medium": "Medium",
    "normal": "Medium",
    "p2": "Medium",
    "low": "Low",
    "minor": "Low",
    "p3": "Low",
    "lowest": "Lowest",
    "trivial": "Lowest",
}


def normalize_priority(raw: str) -> str:
    """Normalize CSV priority/severity values to standard Jira priority names."""
    return PRIORITY_MAP.get(raw.strip().lower(), "Medium")


def build_external_label(bug_id: str) -> str:
    """Build a Jira-safe deterministic label for idempotent ingestion."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "-", bug_id.strip()).strip("-")
    return f"csv-bug-{cleaned or 'unknown'}"


def text_to_adf(sections: list[tuple[str, str]]) -> dict[str, Any]:
    """Convert labeled text sections into Jira Atlassian Document Format (ADF v1)."""
    content: list[dict[str, Any]] = []
    for heading, body in sections:
        if not body or not body.strip():
            continue
        if heading:
            content.append(
                {
                    "type": "heading",
                    "attrs": {"level": 3},
                    "content": [{"type": "text", "text": heading}],
                }
            )
        for para in body.strip().splitlines():
            line = para.strip()
            if line:
                content.append(
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": line}],
                    }
                )
    if not content:
        content.append({"type": "paragraph", "content": [{"type": "text", "text": "No details provided."}]})
    return {"type": "doc", "version": 1, "content": content}


def map_bug_to_jira_payload(bug: BugRecord, config: JiraConfig) -> dict[str, Any]:
    """Build a Jira POST /rest/api/3/issue payload from a BugRecord."""
    cf = config.custom_fields
    sections: list[tuple[str, str]] = [
        ("Description", bug.description or bug.summary),
        ("Steps to Reproduce", bug.steps_to_reproduce),
    ]

    # Embed metadata in Description whenever dedicated custom fields are not configured
    if "module" not in cf and bug.module:
        sections.append(("Module", bug.module))
    if "environment" not in cf and bug.environment:
        sections.append(("Environment", bug.environment))
    if "root_cause" not in cf and bug.root_cause:
        sections.append(("Root Cause Analysis", bug.root_cause))
    if "resolution_details" not in cf and bug.resolution_details:
        sections.append(("Resolution Details", bug.resolution_details))

    labels = sorted({build_external_label(bug.bug_id), "myntra", *bug.labels})

    fields: dict[str, Any] = {
        "project": {"key": config.project_key},
        "issuetype": {"name": config.issue_type},
        "summary": f"[{bug.bug_id}] {bug.summary}"[:255],
        "description": text_to_adf(sections),
        "priority": {"name": normalize_priority(bug.priority)},
        "labels": labels,
    }

    textarea_cf_keys = {
        "steps_to_reproduce",
        "expected_result",
        "actual_result",
        "root_cause",
        "resolution_details",
        "workaround",
        "business_impact",
        "test_data_preconditions",
    }

    def _cf_value(key: str, text: str) -> Any:
        return text_to_adf([("", text)]) if key in textarea_cf_keys else text

    if "root_cause" in cf and bug.root_cause:
        fields[cf["root_cause"]] = _cf_value("root_cause", bug.root_cause)
    if "resolution_details" in cf and bug.resolution_details:
        fields[cf["resolution_details"]] = _cf_value("resolution_details", bug.resolution_details)
    if "module" in cf and bug.module:
        fields[cf["module"]] = bug.module
    if "environment" in cf and bug.environment:
        fields[cf["environment"]] = bug.environment
    if "external_id" in cf:
        fields[cf["external_id"]] = bug.bug_id

    extra_cf_attr_map = {
        "affected_area": "affected_area",
        "customer_impact": "customer_impact",
        "frequency": "frequency",
        "reproducibility": "reproducibility",
        "steps_to_reproduce": "steps_to_reproduce",
        "expected_result": "expected_result",
        "actual_result": "actual_result",
        "workaround": "workaround",
        "rca_status": "rca_status",
        "logs_evidence": "logs_evidence",
        "business_impact": "business_impact",
        "test_data_preconditions": "test_data_preconditions",
    }
    for cf_key, attr in extra_cf_attr_map.items():
        val = getattr(bug, attr, "")
        if cf_key in cf and val:
            fields[cf[cf_key]] = _cf_value(cf_key, val)

    return {"fields": fields}
