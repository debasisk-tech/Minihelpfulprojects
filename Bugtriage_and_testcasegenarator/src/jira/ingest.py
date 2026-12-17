"""CLI & module for ingesting Data/jira_ui_bugs_200.csv into Jira Cloud."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import time
from typing import Any

import pandas as pd

from src.jira.client import JiraClient, JiraClientError, build_adf_description
from src.tools.dataset_loader import load_bug_dataset, validate_dataset_columns
from src.utils.config import JiraConfig, get_jira_config

PRIORITY_MAP: dict[str, str] = {
    "P1": "High",
    "P2": "Medium",
    "P3": "Low",
}


@dataclass(frozen=True)
class IngestionSummary:
    """Result summary for a Jira CSV ingestion run."""

    total_selected: int
    created: int
    skipped: int
    failed: int
    created_keys: list[str]
    errors: list[str]


def _clean_cell(value: Any) -> str:
    """Convert a pandas cell value to a clean stripped string."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    if pd.isna(value):
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text


def normalize_labels(raw_labels: Any, bug_id: str) -> list[str]:
    """Build valid Jira labels (no whitespace) including a unique bug-<id> tag."""
    labels: list[str] = []
    seen: set[str] = set()

    for part in _clean_cell(raw_labels).split(","):
        cleaned = "-".join(part.strip().split())
        if cleaned and cleaned not in seen:
            labels.append(cleaned)
            seen.add(cleaned)

    bug_tag = f"bug-{bug_id.strip().lower()}"
    if bug_id.strip() and bug_tag not in seen:
        labels.append(bug_tag)

    return labels


def map_jira_priority(csv_priority: Any, severity: Any) -> str:
    """Map dataset priority/severity into standard Jira Cloud priority names."""
    prio = _clean_cell(csv_priority).upper()
    sev = _clean_cell(severity).lower()
    if prio == "P1" and sev == "critical":
        return "Highest"
    return PRIORITY_MAP.get(prio, "Medium")


def build_jira_issue_payload(row: dict[str, Any], project_key: str) -> dict[str, Any]:
    """Convert one UI bug CSV row into a Jira REST API v3 create-issue payload.

    Ground-truth fields (root_cause, resolution, test_cases) are intentionally kept
    empty in the Jira ticket so the AI triage workflow generates them without leakage
    and users can fill them in after triage.
    """
    bug_id = _clean_cell(row.get("bug_id"))
    title = _clean_cell(row.get("title"))
    summary_text = f"[{bug_id}] {title}" if bug_id else title
    if len(summary_text) > 255:
        summary_text = summary_text[:252] + "..."

    issue_type = _clean_cell(row.get("issue_type")) or "Bug"
    priority_name = map_jira_priority(row.get("priority"), row.get("severity"))
    labels = normalize_labels(row.get("labels"), bug_id)

    metadata_fields = [
        ("Original Bug ID", bug_id),
        ("Module", _clean_cell(row.get("module"))),
        ("Bug Category", _clean_cell(row.get("bug_category"))),
        ("Severity", _clean_cell(row.get("severity"))),
        ("Reported Priority", _clean_cell(row.get("priority"))),
        ("Reported Status", _clean_cell(row.get("status"))),
        ("Environment", _clean_cell(row.get("environment"))),
        ("Browser", _clean_cell(row.get("browser"))),
        ("Operating System", _clean_cell(row.get("operating_system"))),
        ("Screen Resolution", _clean_cell(row.get("screen_resolution"))),
        ("Affected Version", _clean_cell(row.get("affected_version"))),
        ("Fixed Version", _clean_cell(row.get("fixed_version"))),
        ("Regression Required", _clean_cell(row.get("regression_required"))),
        ("Data Origin", _clean_cell(row.get("data_origin"))),
    ]

    sections = [
        ("Overview", _clean_cell(row.get("description"))),
        ("Preconditions", _clean_cell(row.get("preconditions"))),
        ("Steps to Reproduce", _clean_cell(row.get("steps_to_reproduce"))),
        ("Expected Result", _clean_cell(row.get("expected_result"))),
        ("Actual Result", _clean_cell(row.get("actual_result"))),
        # Intentionally left empty for post-triage user entry (no CSV answer leakage).
        ("Root Cause", ""),
        ("Resolution", ""),
        ("Test Cases", ""),
    ]

    return {
        "fields": {
            "project": {"key": project_key},
            "summary": summary_text,
            "issuetype": {"name": issue_type},
            "priority": {"name": priority_name},
            "labels": labels,
            "description": build_adf_description(metadata_fields, sections),
        }
    }


def fetch_existing_bug_tags(client: JiraClient, project_key: str) -> set[str]:
    """Return existing `bug-*` tags already present in the target Jira project."""
    existing_tags: set[str] = set()
    issues = client.search_jql_all(
        jql=f'project = "{project_key}"',
        fields=["labels"],
    )
    for issue in issues:
        for label in (issue.get("fields") or {}).get("labels") or []:
            if isinstance(label, str) and label.startswith("bug-"):
                existing_tags.add(label.lower())
    return existing_tags


def run_ingestion(
    dry_run: bool = True,
    limit: int | None = None,
    start: int = 1,
    project_key: str | None = None,
    skip_existing: bool = True,
    delay_seconds: float = 0.05,
    client: JiraClient | None = None,
) -> IngestionSummary:
    """Validate dataset and ingest bug records into Jira."""
    if start < 1:
        raise ValueError("--start must be >= 1.")

    df = load_bug_dataset()
    missing = validate_dataset_columns(df)
    if missing:
        raise ValueError(f"Missing required CSV columns: {missing}")

    selected_df = df.iloc[start - 1 :]
    if limit is not None:
        selected_df = selected_df.head(limit)

    records = selected_df.to_dict(orient="records")
    base_cfg = get_jira_config()
    target_project = (project_key or base_cfg.project_key).strip()

    if dry_run:
        sample_payloads = [build_jira_issue_payload(row, target_project) for row in records]
        print(
            f"[DRY RUN] Validated {len(sample_payloads)} bug records for project '{target_project}'."
        )
        return IngestionSummary(
            total_selected=len(sample_payloads),
            created=0,
            skipped=0,
            failed=0,
            created_keys=[],
            errors=[],
        )

    if client is None:
        cfg = JiraConfig(
            base_url=base_cfg.base_url,
            email=base_cfg.email,
            api_token=base_cfg.api_token,
            project_key=target_project,
        )
        client = JiraClient(config=cfg)

    # Verify target project exists before creating issues.
    client.get_project(target_project)

    existing_tags = fetch_existing_bug_tags(client, target_project) if skip_existing else set()
    created_keys: list[str] = []
    errors: list[str] = []
    skipped = 0

    for row in records:
        bug_id = _clean_cell(row.get("bug_id"))
        bug_tag = f"bug-{bug_id.lower()}"
        if skip_existing and bug_tag in existing_tags:
            skipped += 1
            continue

        payload = build_jira_issue_payload(row, target_project)
        try:
            res = client.create_issue(payload)
            key = str(res.get("key", ""))
            created_keys.append(key)
            existing_tags.add(bug_tag)
            print(f"Created {key} for {bug_id}")
        except JiraClientError as exc:
            err_msg = f"{bug_id}: {exc}"
            errors.append(err_msg)
            print(f"FAILED {err_msg}")

        if delay_seconds > 0:
            time.sleep(delay_seconds)

    summary = IngestionSummary(
        total_selected=len(records),
        created=len(created_keys),
        skipped=skipped,
        failed=len(errors),
        created_keys=created_keys,
        errors=errors,
    )
    print(
        f"Ingestion complete -> selected={summary.total_selected}, "
        f"created={summary.created}, skipped={summary.skipped}, failed={summary.failed}"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest UI bugs CSV dataset into Jira.")
    parser.add_argument("--dry-run", action="store_true", help="Validate payloads without calling Jira API.")
    parser.add_argument("--limit", type=int, default=None, help="Max number of rows to process.")
    parser.add_argument("--start", type=int, default=1, help="1-based row index to start from.")
    parser.add_argument("--project", type=str, default=None, help="Override JIRA_PROJECT_KEY.")
    parser.add_argument(
        "--no-skip-existing",
        action="store_true",
        help="Do not skip bugs whose bug-<id> label already exists in Jira.",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.05,
        help="Seconds to pause between Jira issue creations (default: 0.05).",
    )
    args = parser.parse_args()
    run_ingestion(
        dry_run=args.dry_run,
        limit=args.limit,
        start=args.start,
        project_key=args.project,
        skip_existing=not args.no_skip_existing,
        delay_seconds=args.delay,
    )


if __name__ == "__main__":
    main()
