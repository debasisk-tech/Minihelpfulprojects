"""Post-import read-only verification script for MYNTRASYN in Jira Cloud."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.jira.client import JiraClient

EXPECTED_CUSTOM_FIELDS = {
    "Affected Area": "customfield_10237",
    "Customer Impact": "customfield_10238",
    "Frequency": "customfield_10239",
    "Reproducibility": "customfield_10240",
    "Steps to Reproduce": "customfield_10241",
    "Expected Result": "customfield_10242",
    "Actual Result": "customfield_10243",
    "Root Cause Analysis": "customfield_10244",
    "Resolution Details": "customfield_10245",
    "Workaround": "customfield_10246",
    "RCA Status": "customfield_10247",
    "Logs / Evidence": "customfield_10248",
    "Business Impact": "customfield_10249",
    "Test Data / Preconditions": "customfield_10250",
}

RESOLVED_STATUS_NAMES = {"resolved", "done", "closed"}


def fetch_all_project_issues(client: JiraClient, project_key: str) -> list[dict[str, Any]]:
    """Paginate through all issues in project_key using /rest/api/3/search/jql."""
    fields = ["summary", "status", "resolution", *EXPECTED_CUSTOM_FIELDS.values()]
    issues: list[dict[str, Any]] = []
    next_page_token: str | None = None

    while True:
        body: dict[str, Any] = {
            "jql": f'project = "{project_key}" ORDER BY created ASC',
            "maxResults": 100,
            "fields": fields,
        }
        if next_page_token:
            body["nextPageToken"] = next_page_token

        data = client._request("POST", "/rest/api/3/search/jql", json=body)
        batch = data.get("issues", [])
        issues.extend(batch)
        next_page_token = data.get("nextPageToken")
        if not next_page_token or not batch:
            break

    return issues


def verify_imported_issues(project_key: str | None = None) -> dict[str, Any]:
    """Verify counts, resolved/unresolved RCA rules, and custom field population."""
    client = JiraClient()
    key = project_key or client.config.project_key
    issues = fetch_all_project_issues(client, key)

    resolved = []
    unresolved = []
    resolved_missing_rca = 0
    unresolved_with_rca = 0
    cf_nonempty_counts = {name: 0 for name in EXPECTED_CUSTOM_FIELDS}

    for issue in issues:
        fields = issue.get("fields", {})
        status_name = str((fields.get("status") or {}).get("name", "")).strip().lower()
        is_res = status_name in RESOLVED_STATUS_NAMES

        for name, cf_id in EXPECTED_CUSTOM_FIELDS.items():
            if fields.get(cf_id):
                cf_nonempty_counts[name] += 1

        rca = fields.get(EXPECTED_CUSTOM_FIELDS["Root Cause Analysis"])
        res_details = fields.get(EXPECTED_CUSTOM_FIELDS["Resolution Details"])
        resolution_obj = fields.get("resolution")

        if is_res:
            resolved.append(issue.get("key"))
            if not rca or not res_details:
                resolved_missing_rca += 1
        else:
            unresolved.append(issue.get("key"))
            if rca or res_details or resolution_obj:
                unresolved_with_rca += 1

    return {
        "project_key": key,
        "total_imported": len(issues),
        "resolved_count": len(resolved),
        "unresolved_count": len(unresolved),
        "resolved_missing_rca_or_details": resolved_missing_rca,
        "unresolved_with_unexpected_rca_or_resolution": unresolved_with_rca,
        "custom_field_populated_counts": cf_nonempty_counts,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify imported Jira tickets in MYNTRASYN (read-only).")
    parser.add_argument("--project-key", type=str, default=None, help="Override Jira project key.")
    args = parser.parse_args()

    result = verify_imported_issues(project_key=args.project_key)
    print(f"Project: {result['project_key']}")
    print(f"Total tickets: {result['total_imported']} (expected 300)")
    print(f"Resolved: {result['resolved_count']} (expected 200)")
    print(f"Unresolved: {result['unresolved_count']} (expected 100)")
    print(f"Resolved missing RCA/Resolution Details: {result['resolved_missing_rca_or_details']} (expected 0)")
    print(f"Unresolved with unexpected RCA/Resolution: {result['unresolved_with_unexpected_rca_or_resolution']} (expected 0)")
    print("Custom field populated counts:")
    for name, cnt in result["custom_field_populated_counts"].items():
        print(f" - {name}: {cnt}")


if __name__ == "__main__":
    main()
