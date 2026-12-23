"""Jira Cloud REST API v3 client with safe logging, retry/backoff, and read-only metadata APIs."""
from __future__ import annotations

import logging
import threading
import time
from typing import Any

import requests
from requests.auth import HTTPBasicAuth

from src.jira.mapper import build_external_label, text_to_adf
from src.utils.config import JiraConfig, get_jira_config

logger = logging.getLogger(__name__)

STATUS_SYNONYMS: dict[str, tuple[str, ...]] = {
    "resolved": ("resolved", "done", "closed"),
    "done": ("done", "resolved", "closed"),
    "closed": ("closed", "done", "resolved"),
    "new": ("new", "to do", "open", "backlog"),
    "open": ("open", "to do", "new"),
    "in progress": ("in progress", "doing", "in review"),
}


class JiraClientError(RuntimeError):
    """Raised when Jira Cloud REST API returns an unrecoverable error."""


class JiraAuthError(JiraClientError):
    """Raised on 401/403 authentication or permission failures."""


class JiraNotFoundError(JiraClientError):
    """Raised on 404 resource-not-found responses."""


class JiraClient:
    """Thin, testable Jira Cloud REST API v3 client."""

    def __init__(
        self,
        config: JiraConfig | None = None,
        session: requests.Session | None = None,
        max_retries: int = 3,
        timeout: float = 20.0,
    ) -> None:
        self.config = config or get_jira_config()
        self._injected_session = session
        self._thread_local = threading.local()
        self.max_retries = max_retries
        self.timeout = timeout

    @property
    def session(self) -> requests.Session:
        if self._injected_session is not None:
            return self._injected_session
        sess = getattr(self._thread_local, "session", None)
        if sess is None:
            sess = requests.Session()
            self._thread_local.session = sess
        return sess

    def _require_configured(self) -> None:
        if not self.config.is_configured:
            raise JiraClientError(
                "Jira is not configured. Set JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN, "
                "and JIRA_PROJECT_KEY in ecommerce-bug-reporting-agent/.env."
            )

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        self._require_configured()
        url = f"{self.config.base_url}{path}"
        auth = HTTPBasicAuth(self.config.email, self.config.api_token)
        headers = {"Accept": "application/json", "Content-Type": "application/json"}

        for attempt in range(self.max_retries + 1):
            logger.info("Jira API request: %s %s (attempt %d)", method, path, attempt + 1)
            try:
                resp = self.session.request(
                    method=method,
                    url=url,
                    auth=auth,
                    headers=headers,
                    timeout=self.timeout,
                    **kwargs,
                )
            except requests.RequestException as exc:
                if attempt < self.max_retries:
                    time.sleep(min(2 ** attempt, 10.0))
                    continue
                raise JiraClientError(f"Network error calling {method} {path}: {type(exc).__name__}") from exc

            logger.info("Jira API response: %s %s -> %d", method, path, resp.status_code)

            if resp.status_code in {429, 502, 503, 504} and attempt < self.max_retries:
                retry_after = float(resp.headers.get("Retry-After", 2 ** attempt))
                time.sleep(min(retry_after, 30.0))
                continue
            if resp.status_code in {401, 403}:
                raise JiraAuthError(
                    f"Jira authentication/permission error ({resp.status_code}) on {method} {path}. "
                    "Verify JIRA_EMAIL, JIRA_API_TOKEN, and project permissions."
                )
            if resp.status_code == 404:
                raise JiraNotFoundError(f"Jira resource not found (404) on {method} {path}.")
            if resp.status_code >= 400:
                raise JiraClientError(f"Jira {method} {path} failed ({resp.status_code}): {resp.text[:300]}")
            if not resp.text.strip():
                return {}
            return resp.json()

        raise JiraClientError(f"Jira {method} {path} exhausted retries.")

    # -------------------- Read-only connectivity & metadata APIs --------------------

    def verify_connection(self) -> dict[str, Any]:
        """Verify credentials by fetching the current Jira user."""
        return self._request("GET", "/rest/api/3/myself")

    def get_project_details(self, project_key: str | None = None) -> dict[str, Any]:
        """Retrieve project metadata for JIRA_PROJECT_KEY (or override)."""
        key = (project_key or self.config.project_key).strip()
        return self._request("GET", f"/rest/api/3/project/{key}")

    def get_issue_types(self, project_key: str | None = None) -> list[dict[str, Any]]:
        """Retrieve issue types available for the target project."""
        project = self.get_project_details(project_key)
        issue_types = project.get("issueTypes")
        if isinstance(issue_types, list) and issue_types:
            return issue_types
        return list(self._request("GET", "/rest/api/3/issuetype"))

    def get_priorities(self) -> list[dict[str, Any]]:
        """Retrieve available Jira priorities."""
        return list(self._request("GET", "/rest/api/3/priority"))

    def get_statuses(self, project_key: str | None = None) -> list[dict[str, Any]]:
        """Retrieve available statuses and workflow groupings per issue type for the project."""
        key = (project_key or self.config.project_key).strip()
        return list(self._request("GET", f"/rest/api/3/project/{key}/statuses"))

    def get_components(self, project_key: str | None = None) -> list[dict[str, Any]]:
        """Retrieve components configured in the target project."""
        key = (project_key or self.config.project_key).strip()
        return list(self._request("GET", f"/rest/api/3/project/{key}/components"))

    def get_custom_fields(self) -> list[dict[str, Any]]:
        """Retrieve all custom fields defined in the Jira Cloud site."""
        all_fields = list(self._request("GET", "/rest/api/3/field"))
        return [f for f in all_fields if f.get("custom") is True]

    def inspect_project_configuration(self, project_key: str | None = None) -> dict[str, Any]:
        """Run all read-only Jira checks and return a structured configuration summary."""
        user = self.verify_connection()
        project = self.get_project_details(project_key)
        issue_types = project.get("issueTypes") or self.get_issue_types(project_key)
        priorities = self.get_priorities()
        statuses = self.get_statuses(project_key)
        components = self.get_components(project_key)
        custom_fields = self.get_custom_fields()

        return {
            "authenticated_user": {
                "displayName": user.get("displayName"),
                "accountId": user.get("accountId"),
                "active": user.get("active"),
            },
            "project": {
                "id": project.get("id"),
                "key": project.get("key"),
                "name": project.get("name"),
                "style": project.get("style"),
            },
            "issue_types": [it.get("name") for it in issue_types],
            "priorities": [p.get("name") for p in priorities],
            "statuses_by_issue_type": {
                entry.get("name"): [s.get("name") for s in entry.get("statuses", [])]
                for entry in statuses
            },
            "components": [c.get("name") for c in components],
            "custom_fields": [
                {"id": cf.get("id"), "name": cf.get("name"), "schema_type": (cf.get("schema") or {}).get("type")}
                for cf in custom_fields
            ],
        }

    # -------------------- Issue search / write helpers (used in ingestion) --------------------

    def search_by_jql(self, jql: str, max_results: int = 50) -> list[dict[str, Any]]:
        """Search issues using Jira Cloud v3 /search/jql endpoint."""
        data = self._request(
            "POST",
            "/rest/api/3/search/jql",
            json={"jql": jql, "maxResults": max_results, "fields": ["summary", "status", "labels"]},
        )
        return list(data.get("issues", []))

    def find_existing_by_external_id(self, bug_id: str) -> str | None:
        """Return existing Jira issue key if a bug with this external ID was already ingested."""
        label = build_external_label(bug_id)
        jql = f'project = "{self.config.project_key}" AND labels = "{label}"'
        issues = self.search_by_jql(jql, max_results=1)
        if issues:
            return issues[0].get("key")
        return None

    def create_issue(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Create a Jira issue and return the created key/id payload."""
        return self._request("POST", "/rest/api/3/issue", json=payload)

    def get_transitions(self, issue_key: str) -> list[dict[str, Any]]:
        """List available workflow transitions for an issue."""
        data = self._request("GET", f"/rest/api/3/issue/{issue_key}/transitions")
        return list(data.get("transitions", []))

    def transition_issue(self, issue_key: str, target_status: str) -> bool:
        """Transition an issue to target_status (or closest workflow synonym)."""
        desired = target_status.strip().lower()
        candidates = STATUS_SYNONYMS.get(desired, (desired,))
        transitions = self.get_transitions(issue_key)

        for cand in candidates:
            for tr in transitions:
                tr_name = str(tr.get("name", "")).strip().lower()
                to_name = str((tr.get("to") or {}).get("name", "")).strip().lower()
                if cand in {tr_name, to_name}:
                    self._request(
                        "POST",
                        f"/rest/api/3/issue/{issue_key}/transitions",
                        json={"transition": {"id": tr["id"]}},
                    )
                    return True
        return False

    def add_comment(self, issue_key: str, heading: str, body: str) -> dict[str, Any]:
        """Add an ADF comment to an existing Jira issue."""
        return self._request(
            "POST",
            f"/rest/api/3/issue/{issue_key}/comment",
            json={"body": text_to_adf([(heading, body)])},
        )
