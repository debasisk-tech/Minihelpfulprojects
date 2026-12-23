"""Reusable paginated Jira Bug retriever and resolved/unresolved splitter."""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.jira.client import JiraClient
from src.jira.jira_field_mapper import (
    JiraBugTicket,
    map_jira_issue_to_bug_ticket,
    resolve_custom_field_ids,
)
from src.utils.config import PROJECT_ROOT

DEFAULT_REPORT_PATH = PROJECT_ROOT / "docs" / "jira_retrieval_report.md"

STANDARD_RETRIEVAL_FIELDS = [
    "summary",
    "description",
    "status",
    "priority",
    "components",
    "created",
    "updated",
    "environment",
]


@dataclass
class RetrievalResult:
    """Container for retrieved Jira bugs split by resolution state."""

    project_key: str
    all_bugs: list[JiraBugTicket]
    resolved_bugs: list[JiraBugTicket]
    unresolved_bugs: list[JiraBugTicket]
    pages_fetched: int


class JiraRetriever:
    """Retrieves all Bug-type issues from a Jira Cloud project with pagination."""

    def __init__(self, client: JiraClient | None = None, page_size: int = 100) -> None:
        self.client = client or JiraClient()
        self.page_size = min(max(page_size, 1), 100)

    def fetch_all_bugs(self, project_key: str | None = None) -> RetrievalResult:
        """Paginate through all Bug issues in the target Jira project."""
        key = (project_key or self.client.config.project_key).strip()
        cf_ids = resolve_custom_field_ids(self.client.config)
        request_fields = [*STANDARD_RETRIEVAL_FIELDS, *cf_ids.values()]
        jql = f'project = "{key}" AND issuetype = "Bug" ORDER BY created ASC'

        raw_issues: list[dict[str, Any]] = []
        next_page_token: str | None = None
        pages_fetched = 0

        while True:
            body: dict[str, Any] = {
                "jql": jql,
                "maxResults": self.page_size,
                "fields": request_fields,
            }
            if next_page_token:
                body["nextPageToken"] = next_page_token

            data = self.client._request("POST", "/rest/api/3/search/jql", json=body)
            batch = list(data.get("issues") or [])
            pages_fetched += 1
            raw_issues.extend(batch)

            next_page_token = data.get("nextPageToken")
            if not next_page_token or not batch:
                break

        tickets = [map_jira_issue_to_bug_ticket(issue, self.client.config) for issue in raw_issues]
        resolved = [t for t in tickets if t.is_resolved]
        unresolved = [t for t in tickets if not t.is_resolved]

        return RetrievalResult(
            project_key=key,
            all_bugs=tickets,
            resolved_bugs=resolved,
            unresolved_bugs=unresolved,
            pages_fetched=pages_fetched,
        )


def format_retrieval_report(result: RetrievalResult) -> str:
    """Render a Markdown summary report of retrieved resolved vs. unresolved bugs."""
    status_counts = Counter(b.status for b in result.all_bugs)
    priority_counts = Counter(b.priority for b in result.all_bugs)
    rca_populated = sum(1 for b in result.resolved_bugs if b.root_cause_analysis)
    res_populated = sum(1 for b in result.resolved_bugs if b.resolution_details)
    unres_with_rca = sum(1 for b in result.unresolved_bugs if b.root_cause_analysis or b.resolution_details)

    lines = [
        "# Jira Bug Retrieval Report",
        "",
        f"- **Project Key:** `{result.project_key}`",
        f"- **Pages Fetched:** `{result.pages_fetched}`",
        f"- **Total Bugs Retrieved:** `{len(result.all_bugs)}`",
        f"- **Resolved Bugs:** `{len(result.resolved_bugs)}`",
        f"- **Unresolved Bugs:** `{len(result.unresolved_bugs)}`",
        f"- **Status Breakdown:** {dict(status_counts)}",
        f"- **Priority Breakdown:** {dict(priority_counts)}",
        f"- **Resolved with RCA / Resolution Details:** `{rca_populated}` / `{res_populated}`",
        f"- **Unresolved with RCA / Resolution Details:** `{unres_with_rca}`",
        "",
        "## Sample Retrieved Tickets",
        "",
        "| Issue Key | Status | Priority | RCA Populated | Summary |",
        "| :--- | :--- | :--- | :---: | :--- |",
    ]
    samples = result.resolved_bugs[:3] + result.unresolved_bugs[:3]
    for b in samples:
        lines.append(
            f"| `{b.issue_key}` | {b.status} | {b.priority} | {'Yes' if b.root_cause_analysis else 'No'} | {b.summary[:80]} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Retrieve all Bug issues from Jira Cloud and generate report.")
    parser.add_argument("--project-key", type=str, default=None, help="Optional Jira project key override.")
    parser.add_argument("--report", type=str, default=str(DEFAULT_REPORT_PATH), help="Output Markdown report path.")
    args = parser.parse_args()

    result = JiraRetriever().fetch_all_bugs(project_key=args.project_key)
    report_md = format_retrieval_report(result)

    out = Path(args.report)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report_md, encoding="utf-8")

    print(
        f"Retrieved {len(result.all_bugs)} bugs from {result.project_key} "
        f"across {result.pages_fetched} pages: "
        f"resolved={len(result.resolved_bugs)}, unresolved={len(result.unresolved_bugs)}"
    )
    print(f"Report written to: {out}")


if __name__ == "__main__":
    main()
