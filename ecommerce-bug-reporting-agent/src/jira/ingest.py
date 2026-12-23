"""Batch ingestion CLI for loading the 300-bug CSV dataset into Jira Cloud."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.jira.client import JiraClient
from src.jira.mapper import map_bug_to_jira_payload
from src.tools.dataset_loader import BugRecord, load_bug_dataset, summarize_dataset
from src.utils.config import JiraConfig, get_jira_config


@dataclass
class IngestReport:
    """Summary of a batch Jira ingestion run."""

    total: int = 0
    created: int = 0
    skipped_existing: int = 0
    transitioned: int = 0
    failed: int = 0
    dry_run: bool = False
    errors: list[str] = field(default_factory=list)
    sample_payloads: list[dict[str, Any]] = field(default_factory=list)


def ingest_bugs(
    records: list[BugRecord],
    client: JiraClient | None = None,
    config: JiraConfig | None = None,
    dry_run: bool = False,
    skip_existing: bool = True,
) -> IngestReport:
    """Ingest BugRecord items into Jira (or validate payloads in dry_run mode)."""
    cfg = config or (client.config if client else get_jira_config())
    report = IngestReport(total=len(records), dry_run=dry_run)

    if not dry_run and client is None:
        client = JiraClient(config=cfg)

    for bug in records:
        try:
            payload = map_bug_to_jira_payload(bug, cfg)
            if dry_run:
                report.created += 1
                if len(report.sample_payloads) < 2:
                    report.sample_payloads.append({"bug_id": bug.bug_id, "target_status": bug.status, "payload": payload})
                continue

            assert client is not None
            if skip_existing:
                existing_key = client.find_existing_by_external_id(bug.bug_id)
                if existing_key:
                    report.skipped_existing += 1
                    continue

            created = client.create_issue(payload)
            issue_key = created.get("key", "")
            report.created += 1

            if issue_key and bug.status.strip().lower() not in {"", "new", "to do"}:
                if client.transition_issue(issue_key, bug.status):
                    report.transitioned += 1
        except Exception as exc:
            report.failed += 1
            report.errors.append(f"{bug.bug_id}: {exc}")

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest Myntra synthetic bug CSV into Jira Cloud.")
    parser.add_argument("--csv", type=str, default=None, help="Path to the bug CSV dataset.")
    parser.add_argument(
        "--status",
        type=str,
        default="all",
        choices=["all", "resolved", "unresolved"],
        help="Filter which bugs to ingest.",
    )
    parser.add_argument("--limit", type=int, default=None, help="Optional max number of rows to process.")
    parser.add_argument("--dry-run", action="store_true", help="Validate CSV and preview payloads without calling Jira.")
    parser.add_argument("--no-skip-existing", action="store_true", help="Create even if external label already exists.")
    args = parser.parse_args()

    status_filter = None if args.status == "all" else args.status
    records = load_bug_dataset(path=args.csv, status_filter=status_filter)
    if args.limit and args.limit > 0:
        records = records[: args.limit]

    summary = summarize_dataset(records)
    print(f"Loaded {summary['total']} bugs (resolved={summary['resolved']}, unresolved={summary['unresolved']})")

    report = ingest_bugs(
        records=records,
        dry_run=args.dry_run,
        skip_existing=not args.no_skip_existing,
    )
    print(
        f"Ingest complete (dry_run={report.dry_run}): "
        f"created={report.created}, skipped={report.skipped_existing}, "
        f"transitioned={report.transitioned}, failed={report.failed}"
    )
    if report.sample_payloads:
        print("Sample dry-run payload:")
        print(json.dumps(report.sample_payloads[0], indent=2))
    if report.errors:
        print("Errors (first 5):")
        for err in report.errors[:5]:
            print(f" - {err}")


if __name__ == "__main__":
    main()
