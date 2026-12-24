"""Fetch Bugs, Tasks, and User Stories from Jira Cloud REST v3."""
from __future__ import annotations

from typing import Any

import requests
from pydantic import BaseModel

from src.utils.config import JiraConfig, get_jira_config


class JiraWorkItem(BaseModel):
    key: str
    issue_type: str  # Bug | Task | Story
    summary: str
    description: str
    priority: str
    status: str


def _adf_to_text(node: Any) -> str:
    """Recursively extract plain text from Atlassian Document Format (ADF)."""
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return " ".join(_adf_to_text(n) for n in node if n)
    if isinstance(node, dict):
        if node.get("type") == "text":
            return str(node.get("text", ""))
        parts = [_adf_to_text(c) for c in node.get("content", [])]
        return " ".join(p for p in parts if p).strip()
    return ""


def fetch_jira_issues(
    issue_type: str | None = None,
    config: JiraConfig | None = None,
) -> list[JiraWorkItem]:
    """Retrieve Bugs, Tasks, and/or Stories from the configured Jira project."""
    cfg = config or get_jira_config()
    if not cfg.is_configured:
        raise ValueError("Jira credentials are not configured in .env.")

    jql = f"project = {cfg.project_key}"
    if issue_type and issue_type.lower() != "all":
        jql += f' AND issuetype = "{issue_type}"'
    jql += " ORDER BY key ASC"

    items: list[JiraWorkItem] = []
    next_token: str | None = None
    sess = requests.Session()
    sess.auth = (cfg.email, cfg.api_token)
    sess.headers.update({"Accept": "application/json"})

    while True:
        params: dict[str, Any] = {
            "jql": jql,
            "fields": "summary,description,issuetype,priority,status",
            "maxResults": 100,
        }
        if next_token:
            params["nextPageToken"] = next_token
        resp = sess.get(f"{cfg.base_url}/rest/api/3/search/jql", params=params, timeout=20)
        resp.raise_for_status()
        data = resp.json()

        for issue in data.get("issues", []):
            fields = issue.get("fields", {})
            items.append(
                JiraWorkItem(
                    key=issue["key"],
                    issue_type=(fields.get("issuetype") or {}).get("name", "Task"),
                    summary=(fields.get("summary") or "").strip(),
                    description=_adf_to_text(fields.get("description")),
                    priority=(fields.get("priority") or {}).get("name", "Medium"),
                    status=(fields.get("status") or {}).get("name", "To Do"),
                )
            )

        next_token = data.get("nextPageToken")
        if not next_token or data.get("isLast", True):
            break

    return items
