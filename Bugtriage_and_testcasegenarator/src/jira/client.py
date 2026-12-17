"""Jira Cloud REST API v3 client for ticket ingestion and lookup."""
from __future__ import annotations

import re
from typing import Any

import requests

from src.utils.config import JiraConfig, get_jira_config

DEFAULT_TIMEOUT_SECONDS = 20

# Maps structured section headings/labels in our Jira description to normalized dict keys.
DESCRIPTION_FIELD_MAP: dict[str, str] = {
    "original bug id": "original_bug_id",
    "module": "module",
    "bug category": "bug_category",
    "severity": "severity",
    "reported priority": "reported_priority",
    "reported status": "reported_status",
    "regression required": "regression_required",
    "data origin": "data_origin",
    "environment": "environment",
    "browser": "browser",
    "operating system": "operating_system",
    "screen resolution": "screen_resolution",
    "affected version": "affected_version",
    "fixed version": "fixed_version",
}

DESCRIPTION_SECTION_MAP: dict[str, str] = {
    "overview": "description",
    "description": "description",
    "preconditions": "preconditions",
    "steps to reproduce": "steps_to_reproduce",
    "expected result": "expected_result",
    "actual result": "actual_result",
    "root cause": "root_cause",
    "resolution": "resolution",
    "test cases": "test_cases",
}


class JiraClientError(RuntimeError):
    """Raised when a Jira API request fails or returns an error status."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def _extract_error_message(response: requests.Response) -> str:
    """Build a readable error message from a failed Jira HTTP response."""
    try:
        data = response.json()
    except ValueError:
        text = response.text.strip()
        return text[:300] or f"HTTP {response.status_code}"

    parts: list[str] = []
    error_messages = data.get("errorMessages") or []
    if isinstance(error_messages, list):
        parts.extend(str(msg) for msg in error_messages if msg)

    errors = data.get("errors") or {}
    if isinstance(errors, dict):
        parts.extend(f"{k}: {v}" for k, v in errors.items())

    return "; ".join(parts) if parts else f"HTTP {response.status_code}"


def build_adf_description(
    metadata_fields: list[tuple[str, str]],
    sections: list[tuple[str, str]],
) -> dict[str, Any]:
    """Build an Atlassian Document Format (ADF) document from metadata and sections."""
    content: list[dict[str, Any]] = []

    if metadata_fields:
        content.append(
            {
                "type": "heading",
                "attrs": {"level": 3},
                "content": [{"type": "text", "text": "Ticket Metadata"}],
            }
        )
        bullet_items: list[dict[str, Any]] = []
        for label, value in metadata_fields:
            clean_val = value.strip() if value else ""
            bullet_items.append(
                {
                    "type": "listItem",
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {
                                    "type": "text",
                                    "text": f"{label}: ",
                                    "marks": [{"type": "strong"}],
                                },
                                {"type": "text", "text": clean_val or "N/A"},
                            ],
                        }
                    ],
                }
            )
        content.append({"type": "bulletList", "content": bullet_items})

    for heading, body in sections:
        content.append(
            {
                "type": "heading",
                "attrs": {"level": 3},
                "content": [{"type": "text", "text": heading}],
            }
        )
        clean_body = (body or "").strip()
        if not clean_body:
            # Keep an empty paragraph under user-editable headings (e.g. Root Cause).
            content.append({"type": "paragraph", "content": []})
            continue

        for line in clean_body.splitlines():
            stripped = line.strip()
            if stripped:
                content.append(
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": stripped}],
                    }
                )

    return {"type": "doc", "version": 1, "content": content}


def adf_to_text(node: Any) -> str:
    """Convert an Atlassian Document Format (ADF) node tree into plain text."""
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if not isinstance(node, dict):
        return ""

    node_type = node.get("type", "")
    if node_type == "text":
        return str(node.get("text", ""))
    if node_type == "hardBreak":
        return "\n"

    children = node.get("content") or []
    rendered_children = [adf_to_text(child) for child in children]

    if node_type in {"paragraph", "heading"}:
        return "".join(rendered_children).strip()
    if node_type == "listItem":
        inner = "\n".join(part for part in rendered_children if part)
        return f"- {inner}" if inner else ""
    if node_type in {"bulletList", "orderedList"}:
        return "\n".join(part for part in rendered_children if part)
    if node_type == "doc":
        return "\n".join(part for part in rendered_children if part != "")

    return "".join(rendered_children)


def parse_structured_description(text: str) -> dict[str, str]:
    """Extract metadata fields and named sections from a plain-text description."""
    parsed: dict[str, str] = {}
    if not text.strip():
        return parsed

    current_section: str | None = None
    section_buffers: dict[str, list[str]] = {}

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        normalized = line.lower().rstrip(":")
        if normalized in DESCRIPTION_SECTION_MAP:
            current_section = DESCRIPTION_SECTION_MAP[normalized]
            section_buffers.setdefault(current_section, [])
            continue
        if normalized == "ticket metadata":
            current_section = None
            continue

        # Parse bullet or plain "Key: Value" metadata lines.
        kv_candidate = re.sub(r"^[-*]\s+", "", line)
        if ":" in kv_candidate and current_section is None:
            key_part, val_part = kv_candidate.split(":", 1)
            mapped_key = DESCRIPTION_FIELD_MAP.get(key_part.strip().lower())
            if mapped_key:
                parsed[mapped_key] = val_part.strip()
                continue

        if current_section is not None:
            section_buffers.setdefault(current_section, []).append(line)

    for section_key, lines in section_buffers.items():
        parsed[section_key] = "\n".join(lines).strip()

    return parsed


def normalize_issue(issue: dict[str, Any], base_url: str = "") -> dict[str, Any]:
    """Normalize a raw Jira REST v3 issue JSON payload for downstream display & triage."""
    fields = issue.get("fields") or {}
    key = str(issue.get("key", ""))

    raw_description = fields.get("description")
    description_text = (
        adf_to_text(raw_description)
        if isinstance(raw_description, dict)
        else str(raw_description or "")
    )
    parsed_sections = parse_structured_description(description_text)

    comments_raw = ((fields.get("comment") or {}).get("comments")) or []
    comments = [
        {
            "author": ((c.get("author") or {}).get("displayName")) or "Unknown",
            "created": c.get("created", ""),
            "body": adf_to_text(c.get("body")) if isinstance(c.get("body"), dict) else str(c.get("body") or ""),
        }
        for c in comments_raw
    ]

    clean_base = base_url.rstrip("/")
    issue_url = f"{clean_base}/browse/{key}" if clean_base and key else ""

    return {
        "key": key,
        "id": str(issue.get("id", "")),
        "url": issue_url,
        "summary": str(fields.get("summary") or ""),
        "issue_type": str(((fields.get("issuetype") or {}).get("name")) or ""),
        "status": str(((fields.get("status") or {}).get("name")) or ""),
        "priority": str(((fields.get("priority") or {}).get("name")) or ""),
        "labels": list(fields.get("labels") or []),
        "assignee": ((fields.get("assignee") or {}).get("displayName")) or "Unassigned",
        "reporter": ((fields.get("reporter") or {}).get("displayName")) or "Unknown",
        "created": str(fields.get("created") or ""),
        "updated": str(fields.get("updated") or ""),
        "raw_description": description_text,
        "comments": comments,
        # Structured fields parsed from description (empty string if absent)
        "original_bug_id": parsed_sections.get("original_bug_id", ""),
        "description": parsed_sections.get("description", description_text),
        "module": parsed_sections.get("module", ""),
        "bug_category": parsed_sections.get("bug_category", ""),
        "severity": parsed_sections.get("severity", ""),
        "reported_priority": parsed_sections.get("reported_priority", ""),
        "reported_status": parsed_sections.get("reported_status", ""),
        "environment": parsed_sections.get("environment", ""),
        "browser": parsed_sections.get("browser", ""),
        "operating_system": parsed_sections.get("operating_system", ""),
        "screen_resolution": parsed_sections.get("screen_resolution", ""),
        "affected_version": parsed_sections.get("affected_version", ""),
        "fixed_version": parsed_sections.get("fixed_version", ""),
        "regression_required": parsed_sections.get("regression_required", ""),
        "preconditions": parsed_sections.get("preconditions", ""),
        "steps_to_reproduce": parsed_sections.get("steps_to_reproduce", ""),
        "expected_result": parsed_sections.get("expected_result", ""),
        "actual_result": parsed_sections.get("actual_result", ""),
    }


class JiraClient:
    """Client for fetching and creating issues in Jira Cloud."""

    def __init__(
        self,
        config: JiraConfig | None = None,
        session: requests.Session | None = None,
    ) -> None:
        self.config = config or get_jira_config()
        self.session = session or requests.Session()
        if session is None:
            self.session.auth = (self.config.email, self.config.api_token)
            self.session.headers.update(
                {
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                }
            )

    def _ensure_configured(self) -> None:
        if not self.config.is_configured:
            raise JiraClientError(
                "Jira credentials are not configured. Set JIRA_BASE_URL, JIRA_EMAIL, "
                "JIRA_API_TOKEN, and JIRA_PROJECT_KEY in .env."
            )

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        self._ensure_configured()
        url = f"{self.config.base_url.rstrip('/')}{path}"
        kwargs.setdefault("timeout", DEFAULT_TIMEOUT_SECONDS)

        try:
            response = self.session.request(method, url, **kwargs)
        except requests.RequestException as exc:
            raise JiraClientError(f"Jira network error: {exc}") from exc

        if not response.ok:
            msg = _extract_error_message(response)
            raise JiraClientError(
                f"Jira API {method} {path} failed ({response.status_code}): {msg}",
                status_code=response.status_code,
            )

        if response.status_code == 204 or not response.text.strip():
            return {}
        return response.json()

    def list_projects(self) -> list[dict[str, Any]]:
        """List Jira projects visible to the configured account."""
        data = self._request("GET", "/rest/api/3/project/search")
        return list(data.get("values") or [])

    def get_project(self, project_key: str | None = None) -> dict[str, Any]:
        """Fetch metadata for a Jira project."""
        key = (project_key or self.config.project_key).strip()
        return self._request("GET", f"/rest/api/3/project/{key}")

    def search_jql(
        self,
        jql: str,
        fields: list[str] | None = None,
        max_results: int = 50,
    ) -> list[dict[str, Any]]:
        """Execute a single-page JQL query using Jira Cloud REST v3 search endpoint."""
        payload: dict[str, Any] = {"jql": jql, "maxResults": max_results}
        if fields:
            payload["fields"] = fields
        data = self._request("POST", "/rest/api/3/search/jql", json=payload)
        return list(data.get("issues") or [])

    def search_jql_all(
        self,
        jql: str,
        fields: list[str] | None = None,
        page_size: int = 100,
    ) -> list[dict[str, Any]]:
        """Execute a paginated JQL query and return all matching issues."""
        all_issues: list[dict[str, Any]] = []
        next_page_token: str | None = None

        while True:
            payload: dict[str, Any] = {"jql": jql, "maxResults": page_size}
            if fields:
                payload["fields"] = fields
            if next_page_token:
                payload["nextPageToken"] = next_page_token

            data = self._request("POST", "/rest/api/3/search/jql", json=payload)
            all_issues.extend(data.get("issues") or [])

            next_page_token = data.get("nextPageToken")
            if not next_page_token or data.get("isLast", True):
                break

        return all_issues

    def create_issue(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Create a Jira issue from a mapped issue payload."""
        return self._request("POST", "/rest/api/3/issue", json=payload)

    def fetch_ticket(self, ticket_id: str) -> dict[str, Any]:
        """Fetch and normalize a Jira ticket by issue key or original dataset bug ID."""
        clean_id = ticket_id.strip().upper()
        if not clean_id:
            raise JiraClientError("Ticket ID cannot be empty.")

        try:
            raw_issue = self._request("GET", f"/rest/api/3/issue/{clean_id}")
            return normalize_issue(raw_issue, base_url=self.config.base_url)
        except JiraClientError as exc:
            if exc.status_code != 404:
                raise

        # Fallback: look up by original bug label (e.g. bug-ui-105) in the configured project.
        tag = f"bug-{clean_id.lower()}"
        jql = f'project = "{self.config.project_key}" AND labels = "{tag}"'
        matches = self.search_jql(jql=jql, fields=["key"], max_results=1)
        if not matches:
            raise JiraClientError(
                f"Ticket '{clean_id}' was not found by issue key or label '{tag}'.",
                status_code=404,
            )

        # Fetch full issue payload for the matched key/id so all fields & comments are included.
        matched_ref = str(matches[0].get("key") or matches[0].get("id") or "")
        if not matched_ref:
            raise JiraClientError(
                f"Ticket '{clean_id}' matched a Jira record without key or id.",
                status_code=500,
            )
        raw_issue = self._request("GET", f"/rest/api/3/issue/{matched_ref}")
        return normalize_issue(raw_issue, base_url=self.config.base_url)

    def add_comment(self, ticket_key: str, text: str) -> dict[str, Any]:
        """Post a plain-text ADF comment to an existing Jira ticket."""
        clean_key = ticket_key.strip().upper()
        if not clean_key:
            raise JiraClientError("Ticket key cannot be empty.")
        paragraphs = [
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": line}],
            }
            for line in text.splitlines()
            if line.strip()
        ]
        if not paragraphs:
            raise JiraClientError("Comment text cannot be empty.")
        payload = {
            "body": {
                "type": "doc",
                "version": 1,
                "content": paragraphs,
            }
        }
        return self._request("POST", f"/rest/api/3/issue/{clean_key}/comment", json=payload)
