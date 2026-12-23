"""Maps raw Jira Cloud REST API v3 issue payloads (including ADF) into structured bug models."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from src.utils.config import JiraConfig

RESOLVED_STATUSES = {"done", "resolved", "closed"}

DEFAULT_CUSTOM_FIELD_IDS: dict[str, str] = {
    "affected_area": "customfield_10237",
    "frequency": "customfield_10239",
    "reproducibility": "customfield_10240",
    "steps_to_reproduce": "customfield_10241",
    "expected_result": "customfield_10242",
    "actual_result": "customfield_10243",
    "root_cause": "customfield_10244",
    "resolution_details": "customfield_10245",
    "workaround": "customfield_10246",
    "rca_status": "customfield_10247",
}


class JiraBugTicket(BaseModel):
    """Normalized representation of a retrieved Jira Bug ticket."""

    issue_key: str
    summary: str = ""
    description: str = ""
    status: str = ""
    priority: str = ""
    components: list[str] = Field(default_factory=list)
    created_date: str = ""
    updated_date: str = ""
    steps_to_reproduce: str = ""
    expected_result: str = ""
    actual_result: str = ""
    root_cause_analysis: str = ""
    resolution_details: str = ""
    workaround: str = ""
    rca_status: str = ""
    environment: str = ""
    affected_area: str = ""
    reproducibility: str = ""
    frequency: str = ""

    @property
    def is_resolved(self) -> bool:
        return self.status.strip().lower() in RESOLVED_STATUSES


def adf_to_text(value: Any) -> str:
    """Recursively extract plain text from a Jira ADF document or plain string."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        parts = [adf_to_text(item) for item in value]
        return "\n".join(p for p in parts if p).strip()
    if isinstance(value, dict):
        node_type = value.get("type")
        if node_type == "text":
            return str(value.get("text", ""))
        if node_type == "hardBreak":
            return "\n"
        content = value.get("content", [])
        if isinstance(content, list):
            inner = "".join(adf_to_text(child) for child in content) if node_type in {"paragraph", "heading"} else "\n".join(
                adf_to_text(child) for child in content
            )
            return inner.strip()
        if "value" in value:
            return str(value["value"]).strip()
    return str(value).strip()


def resolve_custom_field_ids(config: JiraConfig | None = None) -> dict[str, str]:
    """Merge configured custom field IDs from .env with MYNTRASYN defaults."""
    merged = dict(DEFAULT_CUSTOM_FIELD_IDS)
    if config and config.custom_fields:
        merged.update(config.custom_fields)
    return merged


def _extract_environment_fallback(description_text: str) -> str:
    lines = description_text.splitlines()
    for idx, line in enumerate(lines):
        if line.strip().lower() == "environment" and idx + 1 < len(lines):
            return lines[idx + 1].strip()
    return ""


def map_jira_issue_to_bug_ticket(
    raw_issue: dict[str, Any],
    config: JiraConfig | None = None,
) -> JiraBugTicket:
    """Convert a raw Jira REST API v3 issue dict into a JiraBugTicket."""
    fields = raw_issue.get("fields") or {}
    cf_ids = resolve_custom_field_ids(config)

    status_name = str((fields.get("status") or {}).get("name", "")).strip()
    priority_name = str((fields.get("priority") or {}).get("name", "")).strip()
    components = [
        str(c.get("name", "")).strip()
        for c in (fields.get("components") or [])
        if isinstance(c, dict) and c.get("name")
    ]
    description_text = adf_to_text(fields.get("description"))
    env_text = adf_to_text(fields.get("environment")) or _extract_environment_fallback(description_text)

    return JiraBugTicket(
        issue_key=str(raw_issue.get("key", "")).strip(),
        summary=str(fields.get("summary") or "").strip(),
        description=description_text,
        status=status_name,
        priority=priority_name,
        components=components,
        created_date=str(fields.get("created") or "").strip(),
        updated_date=str(fields.get("updated") or "").strip(),
        steps_to_reproduce=adf_to_text(fields.get(cf_ids["steps_to_reproduce"])),
        expected_result=adf_to_text(fields.get(cf_ids["expected_result"])),
        actual_result=adf_to_text(fields.get(cf_ids["actual_result"])),
        root_cause_analysis=adf_to_text(fields.get(cf_ids["root_cause"])),
        resolution_details=adf_to_text(fields.get(cf_ids["resolution_details"])),
        workaround=adf_to_text(fields.get(cf_ids["workaround"])),
        rca_status=adf_to_text(fields.get(cf_ids["rca_status"])),
        environment=env_text,
        affected_area=adf_to_text(fields.get(cf_ids["affected_area"])),
        reproducibility=adf_to_text(fields.get(cf_ids["reproducibility"])),
        frequency=adf_to_text(fields.get(cf_ids["frequency"])),
    )
